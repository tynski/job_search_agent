"""Exercise the pipeline CLI with a temporary database and mocked services."""

import json
import sys
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock, patch

from agent.collectors.company_boards import CompanyBoardsCollector
from agent.collectors.justjoin_it import JustJoinITCollector
from agent.collectors.nofluffjobs import NoFluffJobsCollector
from agent.models import Listing
from agent.run import main
from agent.storage import find_listings_by_query, get_db_connection, set_pipeline_status


def test_pipeline_filters_scores_and_preserves_tracking_on_rerun(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "config.yaml").write_text(
        "filter:\n  exclude:\n    titles: [manager]\n"
        "  work_type:\n    allowed: [employment]\n"
        "scoring:\n  requests_per_minute: 0\n",
        encoding="utf-8",
    )
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    (data_dir / "profile.yaml").write_text(
        "targets:\n  roles: [Python Engineer]\n", encoding="utf-8"
    )
    (data_dir / "resume.md").write_text(
        "# Synthetic resume\nPython development\n", encoding="utf-8"
    )
    db_path = tmp_path / "pipeline.sqlite"
    monkeypatch.setattr(sys, "argv", ["agent.run", "--db", str(db_path), "--limit", "1"])

    match = Listing(
        id="matching-job",
        source="justjoin_it",
        title="Python Engineer",
        company="Example Software",
        location="Remote",
        remote=True,
        work_type="employment",
        salary=None,
        description="Build Python services.",
        url="https://example.test/matching-job",
        posted_at="2026-01-01",
    )
    rejected = replace(
        match, id="excluded-job", title="Python Manager", url="https://example.test/excluded-job"
    )
    monkeypatch.setattr(JustJoinITCollector, "collect", lambda self: [match, rejected])
    monkeypatch.setattr(NoFluffJobsCollector, "collect", lambda self: [])
    monkeypatch.setattr(CompanyBoardsCollector, "collect", lambda self: [])
    content = json.dumps(
        {
            "skills_match": 8,
            "experience_fit": 8,
            "role_fit": 8,
            "gaps": [],
            "reason": "Matches the synthetic profile.",
        }
    )
    response = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])

    def complete(**kwargs):
        with get_db_connection(db_path) as conn:
            states = dict(conn.execute("SELECT id, status FROM listings").fetchall())
        assert states == {"matching-job": "passed", "excluded-job": "rejected"}
        assert any("Title: Python Engineer" in message["content"] for message in kwargs["messages"])
        return response

    completion = Mock(side_effect=complete)
    with patch("litellm.completion", completion), patch("litellm.completion_cost", return_value=0):
        main()
        completion.assert_called_once()
        output = capsys.readouterr().out
        digest = output.split("Actionable IT Job Matches", 1)[1]
        assert match.url in digest
        assert rejected.url not in digest

        assert set_pipeline_status(match.id, "applied", notes="Synthetic note", db_path=db_path)
        before = find_listings_by_query(match.id, db_path=db_path)
        main()
        completion.assert_called_once()

    assert find_listings_by_query(match.id, db_path=db_path) == before
    output = capsys.readouterr().out
    assert "Top 0 Actionable IT Job Matches" in output
    assert not (data_dir / "jobs.db").exists()
