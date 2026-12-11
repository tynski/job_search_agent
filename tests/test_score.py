"""Tests for LLM scoring and terminal digest (mocking LiteLLM)."""

from pathlib import Path
from traceback import format_exception
from unittest.mock import MagicMock, patch

import pytest
from litellm.exceptions import AuthenticationError, RateLimitError, ServiceUnavailableError

from agent.digest import format_digest_table
from agent.models import Listing
from agent.score import (
    FatalScoringError,
    RateLimiter,
    _execute_completion,
    _parse_and_validate_score_json,
    build_scoring_prompt,
    is_daily_quota_error,
    redact_contact_info,
    run_scoring,
    score_listing,
)
from agent.storage import (
    fetch_top_scored_listings,
    init_db,
    migrate_bad_scored_listings,
    save_listings,
    save_score,
    update_listing_status,
)


def test_parse_and_validate_score_json_valid():
    sample = """{
        "score": 8.5,
        "skills_match": 8.0,
        "experience_fit": 9.0,
        "role_fit": 8.5,
        "gaps": ["Snowflake", "dbt"],
        "reason": "Strong match for Python ETL and cloud requirements."
    }"""
    data = _parse_and_validate_score_json(sample)
    # Deterministically computed: (0.4 * 8.0) + (0.3 * 8.5) + (0.3 * 9.0) = 8.45
    assert data["score"] == 8.45
    assert data["skills_match"] == 8.0
    assert data["gaps"] == ["Snowflake", "dbt"]
    assert "Python ETL" in data["reason"]


def test_parse_and_validate_score_json_with_markdown_fence():
    sample = """```json
    {
        "score": 7.0,
        "skills_match": 7.0,
        "experience_fit": 7.0,
        "role_fit": 7.0,
        "gaps": [],
        "reason": "Decent fit."
    }
    ```"""
    data = _parse_and_validate_score_json(sample)
    assert data["score"] == 7.0
    assert data["gaps"] == []


def test_parse_and_validate_score_json_missing_keys():
    with pytest.raises(ValueError, match="Missing required numeric field"):
        _parse_and_validate_score_json('{"score": 5.0}')


def test_parse_and_validate_score_json_out_of_range():
    with pytest.raises(ValueError, match="out of range"):
        _parse_and_validate_score_json("""{
            "score": 15.0,
            "skills_match": 5.0,
            "experience_fit": 5.0,
            "role_fit": 5.0,
            "gaps": [],
            "reason": "Test"
        }""")


def make_mock_response(content: str):
    mock_resp = MagicMock()
    mock_choice = MagicMock()
    mock_choice.message.content = content
    mock_resp.choices = [mock_choice]
    mock_resp.usage.prompt_tokens = 250
    mock_resp.usage.completion_tokens = 80
    return mock_resp


@patch("litellm.completion")
@patch("litellm.completion_cost", return_value=0.00015)
def test_score_listing_success(mock_cost, mock_completion):
    mock_completion.return_value = make_mock_response("""{
        "score": 9.0,
        "skills_match": 9.5,
        "experience_fit": 8.5,
        "role_fit": 9.0,
        "gaps": [],
        "reason": "Great match for Python solutions engineer."
    }""")

    listing = Listing(
        id="test-1",
        source="justjoin_it",
        title="Solutions Engineer",
        company="AI Corp",
        location="Warszawa",
        remote=True,
        work_type="b2b",
        salary="25000 PLN",
        description="Python, SQL, integrations",
        url="https://example.com/1",
        posted_at="",
    )

    score_data, p_tokens, c_tokens, cost = score_listing(
        listing=listing,
        resume_text="Resume details",
        profile_yaml_text="Profile details",
        model="gemini/gemini-2.5-flash",
    )

    assert score_data["score"] == 9.05
    assert score_data["skills_match"] == 9.5
    assert p_tokens == 250
    assert c_tokens == 80
    assert cost == 0.00015
    assert mock_completion.call_count == 1
    call_kwargs = mock_completion.call_args.kwargs
    assert call_kwargs.get("temperature") == 0.0
    assert call_kwargs.get("seed") == 42
    assert call_kwargs.get("allowed_openai_params") == ["temperature"]


@patch("litellm.completion")
def test_score_listing_503_retries_and_succeeds(mock_completion):
    err_503 = ServiceUnavailableError(
        message="503 Service Unavailable",
        model="gemini/gemini-3.5-flash-lite",
        llm_provider="gemini",
    )
    good_resp = make_mock_response("""{
        "score": 8.0,
        "skills_match": 8.0,
        "experience_fit": 8.0,
        "role_fit": 8.0,
        "gaps": [],
        "reason": "Recovered after retry."
    }""")
    mock_completion.side_effect = [err_503, good_resp]

    listing = Listing(
        id="test-retry-503",
        source="justjoin_it",
        title="Python Engineer",
        company="CloudCorp",
        location="Remote",
        remote=True,
        work_type="b2b",
        salary=None,
        description="Python and SQL",
        url="https://example.com/retry",
        posted_at="",
    )

    score_data, _, _, _ = score_listing(
        listing=listing,
        resume_text="Resume",
        profile_yaml_text="Profile",
        model="gemini/gemini-3.5-flash-lite",
        retry_backoff=0.01,
    )

    assert mock_completion.call_count == 2
    assert score_data["score"] == 8.0
    assert score_data["model"] == "gemini/gemini-3.5-flash-lite"


@patch("litellm.completion")
@patch("litellm.completion_cost", return_value=0.0002)
def test_score_listing_retries_on_invalid_json(mock_cost, mock_completion):
    bad_resp = make_mock_response(
        '{"skills_match": "SYNTHETIC_PARSER_MARKER", "reason": "SYNTHETIC_RESPONSE_MARKER"}'
    )
    good_resp = make_mock_response("""{
        "score": 7.5,
        "skills_match": 8.0,
        "experience_fit": 7.0,
        "role_fit": 7.5,
        "gaps": ["dbt"],
        "reason": "Solid match with minor dbt gap."
    }""")
    mock_completion.side_effect = [bad_resp, good_resp]

    listing = Listing(
        id="test-retry",
        source="justjoin_it",
        title="Data Engineer",
        company="Data Corp",
        location="Remote",
        remote=True,
        work_type="b2b",
        salary="20000 PLN",
        description="Python ETL",
        url="https://example.com/2",
        posted_at="",
    )

    score_data, _, _, _ = score_listing(
        listing=listing,
        resume_text="Private Name works with Python. synthetic@example.test +48 123 456 789",
        profile_yaml_text="https://linkedin.com/in/synthetic https://github.com/synthetic",
        model="gemini/gemini-2.5-flash",
        primary_stack="Python, INTERNAL TERM",
        target_roles="Data Engineer, PRIVATE NAME",
        redact_terms=["Private Name", "Internal Term"],
    )

    assert mock_completion.call_count == 2
    initial, retry = [call.kwargs["messages"] for call in mock_completion.call_args_list]
    assert len(initial) == 1
    assert retry[:-1] == initial
    assert retry[-1]["role"] == "user"
    assert "requested schema" in retry[-1]["content"]
    assert "Python" in initial[0]["content"]
    for messages in (initial, retry):
        payload = "\n".join(message["content"] for message in messages).lower()
        for marker in (
            "synthetic@example.test",
            "123 456 789",
            "linkedin.com/in/synthetic",
            "github.com/synthetic",
            "private name",
            "internal term",
            "synthetic_parser_marker",
            "synthetic_response_marker",
        ):
            assert marker not in payload
    assert score_data["score"] == 7.55
    assert score_data["gaps"] == ["dbt"]


@patch("litellm.completion")
def test_scoring_failure_leaves_status_passed(mock_completion, tmp_path: Path):
    """On scoring failure, listing status must remain 'passed' and error details recorded."""
    mock_completion.return_value = make_mock_response("Malformed json forever")

    db_file = tmp_path / "test_status_passed.db"
    init_db(db_file)

    l1 = Listing(
        id="fail-transient",
        source="test",
        title="Python Dev",
        company="A",
        location="Remote",
        remote=True,
        work_type="b2b",
        salary=None,
        description="Python",
        url="",
        posted_at="",
    )
    save_listings([l1], db_path=db_file)
    update_listing_status("test", "fail-transient", "passed", db_path=db_file)

    with patch("agent.score.DEFAULT_DB_PATH", db_file):
        run_scoring(db_path=db_file, limit=1)

    with sqlite3_connect(db_file) as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT status, score, scoring_attempts, scoring_error_type FROM listings WHERE id = 'fail-transient'"
        )
        row = cursor.fetchone()
        assert row[0] == "passed"  # Status must remain passed!
        assert row[1] is None  # Score must be None
        assert row[2] == 1  # Attempts incremented
        assert row[3] == "invalid_json"


@patch("litellm.completion")
def test_fatal_error_aborts_run(mock_completion, tmp_path: Path, capsys):
    """Fatal auth or config error aborts the run immediately without touching status."""
    auth_err = AuthenticationError(
        message="Invalid API Key. Authorization: SYNTHETIC_AUTH_MARKER",
        model="gemini/gemini-2.5-flash",
        llm_provider="gemini",
    )
    mock_completion.side_effect = auth_err

    db_file = tmp_path / "test_fatal.db"
    init_db(db_file)

    l1 = Listing(
        id="item-fatal",
        source="test",
        title="Python Dev",
        company="A",
        location="Remote",
        remote=True,
        work_type="b2b",
        salary=None,
        description="Python",
        url="",
        posted_at="",
    )
    save_listings([l1], db_path=db_file)
    update_listing_status("test", "item-fatal", "passed", db_path=db_file)

    with pytest.raises(FatalScoringError, match="HTTP 401") as error:
        run_scoring(db_path=db_file, limit=1)
    assert "SYNTHETIC_AUTH_MARKER" not in "".join(format_exception(error.value))
    assert "SYNTHETIC_AUTH_MARKER" not in capsys.readouterr().out

    # Verify status was NOT modified
    with sqlite3_connect(db_file) as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT status, scoring_attempts, scoring_error_text FROM listings WHERE id = 'item-fatal'"
        )
        row = cursor.fetchone()
        assert row[0] == "passed"
        assert row[1] == 0  # Attempts counter untouched!
        assert row[2] is None


@patch("litellm.completion")
def test_transient_error_continues_with_next_listing(mock_completion, tmp_path: Path, capsys):
    """A transient error on one listing logs failure, keeps status passed, and continues."""
    err_503 = ServiceUnavailableError(
        message="503 Service Unavailable. Request body: SYNTHETIC_REQUEST_MARKER",
        model="gemini/gemini-2.5-flash",
        llm_provider="gemini",
    )
    good_resp = make_mock_response("""{
        "score": 8.0,
        "skills_match": 8.0,
        "experience_fit": 8.0,
        "role_fit": 8.0,
        "gaps": [],
        "reason": "Success"
    }""")
    # Listing 1 fails after exhausting retries (4 503s: initial + 3 retries), Listing 2 succeeds
    mock_completion.side_effect = [err_503, err_503, err_503, err_503, good_resp]

    db_file = tmp_path / "test_continue.db"
    init_db(db_file)

    l1 = Listing(
        id="1",
        source="t",
        title="Dev 1",
        company="A",
        location="",
        remote=True,
        work_type="",
        salary="",
        description="",
        url="",
        posted_at="",
    )
    l2 = Listing(
        id="2",
        source="t",
        title="Dev 2",
        company="B",
        location="",
        remote=True,
        work_type="",
        salary="",
        description="",
        url="",
        posted_at="",
    )
    save_listings([l1, l2], db_path=db_file)
    update_listing_status("t", "1", "passed", db_path=db_file)
    update_listing_status("t", "2", "passed", db_path=db_file)

    with patch("time.sleep"):
        run_scoring(db_path=db_file, limit=2)

    output = capsys.readouterr().out
    assert "SYNTHETIC_REQUEST_MARKER" not in output
    assert "HTTP 503" in output
    with sqlite3_connect(db_file) as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, status, score, scoring_attempts, scoring_error_text, scoring_error_type "
            "FROM listings ORDER BY id"
        )
        rows = cursor.fetchall()
        # Item 1 remained passed
        assert rows[0][0] == "1"
        assert rows[0][1] == "passed"
        assert rows[0][2] is None
        assert rows[0][3] == 1
        assert rows[0][4] == "Scoring failed (HTTP 503)."
        assert rows[0][5] == "service_unavailable_503"

        # Item 2 succeeded and was scored
        assert rows[1][0] == "2"
        assert rows[1][1] == "scored"
        assert rows[1][2] == 8.0


@patch("litellm.completion")
def test_skip_listings_after_max_attempts(mock_completion, tmp_path: Path):
    """Listings that have reached max_attempts are skipped."""
    db_file = tmp_path / "test_max_attempts.db"
    init_db(db_file)

    l1 = Listing(
        id="maxed",
        source="t",
        title="Dev",
        company="A",
        location="",
        remote=True,
        work_type="",
        salary="",
        description="",
        url="",
        posted_at="",
    )
    save_listings([l1], db_path=db_file)
    update_listing_status("t", "maxed", "passed", db_path=db_file)

    with sqlite3_connect(db_file) as conn:
        conn.execute("UPDATE listings SET scoring_attempts = 3 WHERE id = 'maxed'")

    run_scoring(db_path=db_file, limit=5)
    # LLM should never be called because listing exceeded max_attempts=3
    assert mock_completion.call_count == 0


def test_migration_fixes_bad_scored_rows(tmp_path: Path):
    """One-off migration resets listings with status 'scored' and empty score or scoring_error."""
    db_file = tmp_path / "test_mig.db"
    init_db(db_file)

    l1 = Listing(
        id="1",
        source="t",
        title="No Score",
        company="A",
        location="",
        remote=True,
        work_type="",
        salary="",
        description="",
        url="",
        posted_at="",
    )
    l2 = Listing(
        id="2",
        source="t",
        title="Has Error",
        company="B",
        location="",
        remote=True,
        work_type="",
        salary="",
        description="",
        url="",
        posted_at="",
    )
    l3 = Listing(
        id="3",
        source="t",
        title="Valid Scored",
        company="C",
        location="",
        remote=True,
        work_type="",
        salary="",
        description="",
        url="",
        posted_at="",
    )
    save_listings([l1, l2, l3], db_path=db_file)

    # 1. status=scored but score is NULL
    with sqlite3_connect(db_file) as conn:
        conn.execute("UPDATE listings SET status = 'scored', score = NULL WHERE id = '1'")
        # 2. status=scored with score but has rejection_reason with scoring_error
        conn.execute(
            "UPDATE listings SET status = 'scored', score = 7.0, rejection_reason = 'scoring_error: 404' WHERE id = '2'"
        )
        # 3. status=scored with score and no error
        conn.execute(
            "UPDATE listings SET status = 'scored', score = 9.0, rejection_reason = NULL WHERE id = '3'"
        )

    changed = migrate_bad_scored_listings(db_file)
    assert changed == 2

    # Verify backup exists
    assert (tmp_path / "test_mig.db.bak").exists()

    with sqlite3_connect(db_file) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, status, score, scoring_attempts FROM listings ORDER BY id")
        rows = cursor.fetchall()
        # Item 1 reset to passed
        assert rows[0][0] == "1" and rows[0][1] == "passed" and rows[0][2] is None
        # Item 2 reset to passed
        assert (
            rows[1][0] == "2" and rows[1][1] == "passed" and rows[1][2] is None and rows[1][3] >= 1
        )
        # Item 3 remains scored
        assert rows[2][0] == "3" and rows[2][1] == "scored" and rows[2][2] == 9.0


@patch("litellm.completion")
def test_prompt_version_caching(mock_completion, tmp_path: Path):
    mock_completion.return_value = make_mock_response("""{
        "score": 8.0,
        "skills_match": 8.0,
        "experience_fit": 8.0,
        "role_fit": 8.0,
        "gaps": [],
        "reason": "Good."
    }""")

    db_file = tmp_path / "test_cache.db"
    init_db(db_file)

    l1 = Listing(
        id="cache-item",
        source="test",
        title="Python Engineer",
        company="A",
        location="Remote",
        remote=True,
        work_type="b2b",
        salary=None,
        description="Python",
        url="",
        posted_at="",
    )
    save_listings([l1], db_path=db_file)
    update_listing_status("test", "cache-item", "passed", db_path=db_file)

    # First run scores the listing
    run_scoring(db_path=db_file, limit=5)
    assert mock_completion.call_count == 1

    # Second run with same prompt version should skip (0 new calls)
    run_scoring(db_path=db_file, limit=5)
    assert mock_completion.call_count == 1


def test_digest_ranking_order(tmp_path: Path):
    db_file = tmp_path / "test_digest.db"
    init_db(db_file)

    l1 = Listing(
        id="1",
        source="t",
        title="Job Low",
        company="A",
        location="",
        remote=True,
        work_type="",
        salary="",
        description="",
        url="",
        posted_at="",
    )
    l2 = Listing(
        id="2",
        source="t",
        title="Job High",
        company="B",
        location="",
        remote=True,
        work_type="",
        salary="",
        description="",
        url="",
        posted_at="",
    )
    l3 = Listing(
        id="3",
        source="t",
        title="Job Mid",
        company="C",
        location="",
        remote=True,
        work_type="",
        salary="",
        description="",
        url="",
        posted_at="",
    )
    save_listings([l1, l2, l3], db_path=db_file)

    save_score(
        "t",
        "1",
        {
            "score": 6.5,
            "skills_match": 6,
            "experience_fit": 6,
            "role_fit": 6,
            "gaps": [],
            "reason": "Low",
            "model": "m",
            "prompt_version": "v1.0",
        },
        db_path=db_file,
    )
    save_score(
        "t",
        "2",
        {
            "score": 9.5,
            "skills_match": 9,
            "experience_fit": 9,
            "role_fit": 9,
            "gaps": [],
            "reason": "High",
            "model": "m",
            "prompt_version": "v1.0",
        },
        db_path=db_file,
    )
    save_score(
        "t",
        "3",
        {
            "score": 8.0,
            "skills_match": 8,
            "experience_fit": 8,
            "role_fit": 8,
            "gaps": [],
            "reason": "Mid",
            "model": "m",
            "prompt_version": "v1.0",
        },
        db_path=db_file,
    )

    top = fetch_top_scored_listings(limit=10, db_path=db_file)
    assert len(top) == 3
    assert top[0]["id"] == "2" and top[0]["score"] == 9.5
    assert top[1]["id"] == "3" and top[1]["score"] == 8.0
    assert top[2]["id"] == "1" and top[2]["score"] == 6.5

    table_text = format_digest_table(top)
    assert "Job High" in table_text
    assert "9.5" in table_text


@patch("litellm.completion")
def test_score_listing_no_temperature_when_unconfigured(mock_completion):
    mock_completion.return_value = make_mock_response("""{
        "score": 8.0,
        "skills_match": 8.0,
        "experience_fit": 8.0,
        "role_fit": 8.0,
        "gaps": [],
        "reason": "Good."
    }""")

    listing = Listing(
        id="test-no-temp",
        source="test",
        title="Python Dev",
        company="A",
        location="Remote",
        remote=True,
        work_type="b2b",
        salary=None,
        description="Python",
        url="",
        posted_at="",
    )

    score_listing(
        listing=listing,
        resume_text="Resume",
        profile_yaml_text="Profile",
        model="gemini/gemini-3.8-flash",
        temperature=None,
    )

    assert mock_completion.call_count == 1
    call_kwargs = mock_completion.call_args.kwargs
    assert "temperature" not in call_kwargs
    assert call_kwargs.get("drop_params") is True


@patch("litellm.completion")
def test_score_listing_passes_temperature_when_set(mock_completion):
    mock_completion.return_value = make_mock_response("""{
        "score": 8.0,
        "skills_match": 8.0,
        "experience_fit": 8.0,
        "role_fit": 8.0,
        "gaps": [],
        "reason": "Good."
    }""")

    listing = Listing(
        id="test-with-temp",
        source="test",
        title="Python Dev",
        company="A",
        location="Remote",
        remote=True,
        work_type="b2b",
        salary=None,
        description="Python",
        url="",
        posted_at="",
    )

    score_listing(
        listing=listing,
        resume_text="Resume",
        profile_yaml_text="Profile",
        model="gemini/gemini-3.8-flash",
        temperature=0.3,
    )

    assert mock_completion.call_count == 1
    call_kwargs = mock_completion.call_args.kwargs
    assert call_kwargs.get("temperature") == 0.3
    assert call_kwargs.get("drop_params") is True


@patch("litellm.completion")
def test_execute_completion_retries_transient_error(mock_completion):
    err_503 = ServiceUnavailableError(
        message="503 Service Unavailable",
        model="gemini/gemini-2.5-flash",
        llm_provider="gemini",
    )
    good_resp = make_mock_response('{"score": 9.0}')
    mock_completion.side_effect = [err_503, good_resp]

    kwargs = {
        "model": "gemini/gemini-2.5-flash",
        "messages": [{"role": "user", "content": "hi"}],
    }
    resp = _execute_completion(
        call_kwargs=kwargs,
        num_retries=2,
        retry_backoff=0.01,
    )
    assert resp == good_resp
    assert mock_completion.call_count == 2


def test_parse_and_validate_score_json_overwrites_with_formula():
    """Even if LLM generates a mathematically wrong score, Python re-computes it deterministically."""
    sample = """{
        "score": 4.0,
        "skills_match": 8.0,
        "experience_fit": 9.0,
        "role_fit": 8.5,
        "gaps": [],
        "reason": "Test exact calculation."
    }"""
    data = _parse_and_validate_score_json(sample)
    # (0.4 * 8.0) + (0.3 * 8.5) + (0.3 * 9.0) = 3.2 + 2.55 + 2.7 = 8.45
    assert data["score"] == 8.45


@patch("litellm.completion")
def test_score_listing_seed_and_temp_defaults(mock_completion):
    mock_completion.return_value = make_mock_response("""{
        "skills_match": 8.0,
        "experience_fit": 8.0,
        "role_fit": 8.0,
        "gaps": [],
        "reason": "Deterministic."
    }""")

    listing = Listing(
        id="test-defaults",
        source="test",
        title="Python Dev",
        company="A",
        location="Remote",
        remote=True,
        work_type="b2b",
        salary=None,
        description="Python",
        url="",
        posted_at="",
    )

    score_data, _, _, _ = score_listing(
        listing=listing,
        resume_text="Resume",
        profile_yaml_text="Profile",
        model="gemini/gemini-3.5-flash-lite",
    )

    assert mock_completion.call_count == 1
    call_kwargs = mock_completion.call_args.kwargs
    assert call_kwargs.get("temperature") == 0.0
    assert call_kwargs.get("seed") == 42
    assert call_kwargs.get("allowed_openai_params") == ["temperature"]
    assert score_data["score"] == 8.0
    assert score_data["prompt_version"] == "v1.1"


def sqlite3_connect(path: Path):
    import sqlite3

    return sqlite3.connect(path)


def test_redact_contact_info_removes_pii_and_preserves_skills_and_dates():
    raw = (
        "Candidate: Jan Kowalski\n"
        "Email: jan.kowalski+jobs@gmail.com | Backup: test@company.co.uk\n"
        "Phone PL: +48 532 410 521 / 532-410-521 / 500600700\n"
        "Phone Intl: +1 (555) 123-4567 / +44 20 7946 0958\n"
        "GitHub: https://github.com/jkowalski | LinkedIn: linkedin.com/in/jan-kowalski-123/\n"
        "Experience: 4.5 years (2022-2026, 01.2023 - 05.2025)\n"
        "Skills: Python 4.0, SQL, Azure Functions, Pytest, REST APIs\n"
    )
    redacted = redact_contact_info(raw, redact_terms=["Jan Kowalski"])

    assert "jan.kowalski+jobs@gmail.com" not in redacted
    assert "test@company.co.uk" not in redacted
    assert "+48 532 410 521" not in redacted
    assert "532-410-521" not in redacted
    assert "500600700" not in redacted
    assert "+1 (555) 123-4567" not in redacted
    assert "+44 20 7946 0958" not in redacted
    assert "github.com/jkowalski" not in redacted
    assert "linkedin.com/in/jan-kowalski-123/" not in redacted
    assert "Jan Kowalski" not in redacted

    assert "[REDACTED_EMAIL]" in redacted
    assert "[REDACTED_PHONE]" in redacted
    assert "[REDACTED_URL]" in redacted
    assert "[REDACTED]" in redacted

    # Skills and dates must stay intact
    assert "4.5 years" in redacted
    assert "2022-2026" in redacted
    assert "01.2023 - 05.2025" in redacted
    assert "Python 4.0, SQL, Azure Functions, Pytest, REST APIs" in redacted


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("0044 20 7946 0958", "[REDACTED_PHONE]"),
        ("(22) 123-45-67", "[REDACTED_PHONE]"),
        ("https://pl.linkedin.com/in/example", "[REDACTED_URL]"),
        ("+48 532 410 521\n2025-01-01", "[REDACTED_PHONE]\n2025-01-01"),
    ],
)
def test_redact_contact_info_variants(raw, expected):
    assert redact_contact_info(raw) == expected


def test_build_scoring_prompt_prefix_caching_and_no_hardcoded_name():
    listing_a = Listing(
        id="a1",
        source="justjoin_it",
        title="Python Engineer",
        company="Alpha Corp",
        location="Warsaw",
        remote=True,
        work_type="b2b",
        salary="20000 PLN",
        description="Build Python APIs.",
        url="https://example.com/a1",
        posted_at="2026-01-01",
    )
    listing_b = Listing(
        id="b2",
        source="nofluffjobs",
        title="Data Engineer",
        company="Beta Ltd",
        location="Remote",
        remote=True,
        work_type="uop",
        salary="18000 PLN",
        description="Maintain ETL pipelines.",
        url="https://example.com/b2",
        posted_at="2026-01-02",
    )

    prompt_a = build_scoring_prompt(listing_a, "My Resume", "My Profile")
    prompt_b = build_scoring_prompt(listing_b, "My Resume", "My Profile")

    assert "Bartosz" not in prompt_a
    assert "Tyński" not in prompt_a
    assert "the candidate" in prompt_a

    marker = "### JOB LISTING TO EVALUATE:"
    assert marker in prompt_a
    assert marker in prompt_b
    prefix_a = prompt_a.split(marker)[0]
    prefix_b = prompt_b.split(marker)[0]
    assert prefix_a == prefix_b
    assert prompt_a.strip().endswith("Respond with a single JSON object only.")


def test_build_scoring_prompt_uses_custom_rubric_config():
    listing = Listing(
        id="c1",
        source="test",
        title="Cloud Engineer",
        company="Cloud Co",
        location="Remote",
        remote=True,
        work_type="b2b",
        salary=None,
        description="GCP and Terraform.",
        url="",
        posted_at="",
    )
    prompt = build_scoring_prompt(
        listing=listing,
        resume_text="Resume",
        profile_yaml_text="Profile",
        experience_years=6.0,
        primary_stack="Go, GCP, Terraform",
        target_roles="Cloud Engineer, Platform Engineer",
    )
    assert "~6 years" in prompt
    assert "Go, GCP, Terraform" in prompt
    assert "Cloud Engineer, Platform Engineer" in prompt


def test_rate_limiter_spaces_calls_with_mocked_clock():
    now = [100.0]
    sleeps: list[float] = []

    def fake_clock() -> float:
        return now[0]

    def fake_sleep(sec: float) -> None:
        sleeps.append(sec)
        now[0] += sec

    limiter = RateLimiter(requests_per_minute=12.0, clock=fake_clock, sleep_fn=fake_sleep)
    # 12 RPM => 5.0s interval
    limiter.wait()  # t=100.0, no sleep
    now[0] += 1.5  # t=101.5
    limiter.wait()  # should sleep 3.5s -> t=105.0
    now[0] += 6.0  # t=111.0
    limiter.wait()  # elapsed >= 5.0s, no sleep

    assert sleeps == [pytest.approx(3.5)]


@patch("time.sleep")
@patch("time.monotonic")
@patch("litellm.completion")
def test_per_minute_429_retries_with_backoff(mock_completion, mock_clock, mock_sleep):
    now = 100.0
    call_times = []

    def advance_clock(seconds):
        nonlocal now
        now += seconds

    mock_clock.side_effect = lambda: now
    mock_sleep.side_effect = advance_clock
    err_429 = RateLimitError(
        message="429 RESOURCE_EXHAUSTED: requests per minute limit exceeded",
        model="gemini/gemini-3.5-flash-lite",
        llm_provider="gemini",
    )
    good_resp = make_mock_response("""{
        "skills_match": 8.0,
        "experience_fit": 8.0,
        "role_fit": 8.0,
        "gaps": [],
        "reason": "Succeeded after per-minute 429 retry."
    }""")
    responses = iter([err_429, make_mock_response("Invalid JSON"), good_resp])

    def complete(**kwargs):
        call_times.append(now)
        response = next(responses)
        if isinstance(response, Exception):
            raise response
        return response

    mock_completion.side_effect = complete

    listing = Listing(
        id="rpm-429",
        source="test",
        title="Python Dev",
        company="A",
        location="Remote",
        remote=True,
        work_type="b2b",
        salary=None,
        description="Python",
        url="",
        posted_at="",
    )

    score_data, _, _, _ = score_listing(
        listing=listing,
        resume_text="Resume",
        profile_yaml_text="Profile",
        model="gemini/gemini-3.5-flash-lite",
        num_retries=2,
        retry_backoff=1.0,
    )
    assert score_data["score"] == 8.0
    assert call_times == [100.0, 105.0, 110.0]
    assert [call.args[0] for call in mock_sleep.call_args_list] == [1.0, 4.0, 5.0]


@patch("litellm.completion")
def test_daily_quota_stops_run_gracefully_without_recording_failures(
    mock_completion, tmp_path: Path, capsys
):
    db_path = tmp_path / "daily_quota.db"
    init_db(db_path)

    cfg_path = tmp_path / "config.yaml"
    cfg_path.write_text(
        "scoring:\n  requests_per_minute: 0\n  max_listings_per_run: 10\n"
        "  redact_terms: ['Private Name']\n",
        encoding="utf-8",
    )
    resume_path = tmp_path / "resume.md"
    resume_text = "Private Name\nPython engineer\nname@example.com"
    resume_path.write_text(resume_text, encoding="utf-8")
    profile_path = tmp_path / "profile.yaml"
    profile_text = "candidate:\n  name: Private Name\n  github: https://github.com/example\n"
    profile_path.write_text(profile_text, encoding="utf-8")

    l1 = Listing(
        id="q1",
        source="test",
        title="Python Dev 1",
        company="A",
        location="Remote",
        remote=True,
        work_type="b2b",
        salary=None,
        description="Python",
        url="https://example.com/1",
        posted_at="",
    )
    l2 = Listing(
        id="q2",
        source="test",
        title="Python Dev 2",
        company="B",
        location="Remote",
        remote=True,
        work_type="b2b",
        salary=None,
        description="Python",
        url="https://example.com/2",
        posted_at="",
    )
    l3 = Listing(
        id="q3",
        source="test",
        title="Python Dev 3",
        company="C",
        location="Remote",
        remote=True,
        work_type="b2b",
        salary=None,
        description="Python",
        url="https://example.com/3",
        posted_at="",
    )
    save_listings([l1, l2, l3], db_path=db_path)
    for index, listing in enumerate((l1, l2, l3)):
        update_listing_status("test", listing.id, "passed", db_path=db_path)
        with sqlite3_connect(db_path) as conn:
            conn.execute(
                "UPDATE listings SET collected_at = ? WHERE source = ? AND id = ?",
                (f"2026-01-0{3 - index}", listing.source, listing.id),
            )

    good_resp = make_mock_response("""{
        "skills_match": 8.0,
        "experience_fit": 8.0,
        "role_fit": 8.0,
        "gaps": [],
        "reason": "Good fit."
    }""")
    quota_err = RateLimitError(
        message="RESOURCE_EXHAUSTED: Quota exceeded for requests per day. SYNTHETIC_QUOTA_MARKER",
        model="gemini/gemini-3.5-flash-lite",
        llm_provider="gemini",
    )
    mock_completion.side_effect = [good_resp, quota_err]

    assert is_daily_quota_error(quota_err) is True

    # Should exit normally (no exception raised)
    run_scoring(
        db_path=db_path,
        config_path=cfg_path,
        profile_path=profile_path,
        resume_path=resume_path,
    )

    # Should NOT retry quota_err: 1 call for q1, 1 call for q2 = 2 calls total
    assert mock_completion.call_count == 2
    sent_prompt = mock_completion.call_args_list[0].kwargs["messages"][0]["content"]
    assert "Python engineer" in sent_prompt
    assert sent_prompt.count("[REDACTED]") == 2
    assert "name@example.com" not in sent_prompt
    assert "github.com/example" not in sent_prompt
    assert resume_path.read_text(encoding="utf-8") == resume_text
    assert profile_path.read_text(encoding="utf-8") == profile_text

    out = capsys.readouterr().out
    assert "DAILY QUOTA EXCEEDED" in out
    assert "SYNTHETIC_QUOTA_MARKER" not in out
    assert "Scoring Summary:" in out
    assert "Successfully scored: 1" in out
    assert "Transient failures:  0" in out

    with sqlite3_connect(db_path) as conn:
        rows = conn.execute(
            """
            SELECT id, status, score, scoring_attempts, scoring_error_text,
                   scoring_error_type, scoring_error_at
            FROM listings ORDER BY id
            """
        ).fetchall()
    assert rows == [
        ("q1", "scored", 8.0, 0, None, None, None),
        ("q2", "passed", None, 0, None, None, None),
        ("q3", "passed", None, 0, None, None, None),
    ]
