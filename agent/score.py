"""LLM Scoring module using LiteLLM with fallback and retry resilience."""

import json
import re
import sys
import time
from pathlib import Path
from typing import Any, Optional

import litellm
from dotenv import load_dotenv

from agent.config import load_scoring_config, load_text
from agent.models import Listing
from agent.storage import (
    DEFAULT_DB_PATH,
    count_skipped_max_attempts,
    fetch_passed_unscored_listings,
    init_db,
    migrate_bad_scored_listings,
    record_scoring_failure,
    save_score,
)

# Load environment variables (.env)
load_dotenv()


DEFAULT_EXPERIENCE_YEARS = 4.5
DEFAULT_PRIMARY_STACK = "Python, SQL, ETL, Cloud Azure/AWS, REST APIs, Pytest"
DEFAULT_TARGET_ROLES = "Python Engineer, Solutions Engineer, Data Engineer, Applied AI, ETL"

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PROFILE_URL_RE = re.compile(
    r"(?<![\w.-])(?:https?://)?(?:[a-z0-9-]+\.)*(?:github\.com|linkedin\.com)/[^\s)\]>\"',]+",
    re.IGNORECASE,
)
_INTL_PHONE_RE = re.compile(
    r"(?<!\w)(?:\+|00)\d{1,3}[ .\t-]?(?:\(?\d{1,4}\)?[ .\t-]?){2,4}\d{2,4}(?!\w)"
)
_LOCAL_PHONE_RE = re.compile(
    r"(?<!\w)(?:\d{3}[ \t-]\d{3}[ \t-]\d{3}|"
    r"(?:\(\d{2}\)|\d{2})[ \t-]?\d{3}[ \t-]\d{2}[ \t-]\d{2}|\d{9})(?!\w)"
)


class FatalScoringError(Exception):
    """Fatal error (authentication, 404, invalid model) that aborts the run immediately."""

    pass


class DailyQuotaExceeded(Exception):
    """Daily LLM quota exhausted; stops the scoring run gracefully without retrying."""

    pass


class RateLimiter:
    """Simple standard-library request throttler using a monotonic clock."""

    def __init__(
        self,
        requests_per_minute: float = 12.0,
        clock: Any = None,
        sleep_fn: Any = None,
    ) -> None:
        self.min_interval = (
            60.0 / requests_per_minute if requests_per_minute and requests_per_minute > 0 else 0.0
        )
        self._clock = clock
        self._sleep = sleep_fn
        self._last_call: Optional[float] = None

    def wait(self) -> None:
        """Sleep if needed to respect the configured requests-per-minute spacing."""
        if self.min_interval <= 0:
            return
        clock = self._clock or time.monotonic
        sleep_fn = self._sleep or time.sleep
        now = clock()
        if self._last_call is not None:
            elapsed = now - self._last_call
            if elapsed < self.min_interval:
                sleep_fn(self.min_interval - elapsed)
                now = clock()
        self._last_call = now


def redact_contact_info(
    text: str,
    redact_terms: Optional[list[str] | str] = None,
) -> str:
    """Remove personal contact info (emails, phones, profile URLs, extra terms) from text."""
    if not text:
        return text

    result = _EMAIL_RE.sub("[REDACTED_EMAIL]", text)
    result = _PROFILE_URL_RE.sub("[REDACTED_URL]", result)
    result = _INTL_PHONE_RE.sub("[REDACTED_PHONE]", result)
    result = _LOCAL_PHONE_RE.sub("[REDACTED_PHONE]", result)

    terms: list[str] = []
    if isinstance(redact_terms, str):
        if redact_terms.strip():
            terms = [redact_terms.strip()]
    elif isinstance(redact_terms, list):
        terms = [str(t).strip() for t in redact_terms if str(t).strip()]

    for term in sorted(terms, key=len, reverse=True):
        result = re.sub(re.escape(term), "[REDACTED]", result, flags=re.IGNORECASE)

    return result


def is_daily_quota_error(exc: Exception) -> bool:
    """Check if exception indicates daily quota exhaustion (non-retryable)."""
    if isinstance(exc, DailyQuotaExceeded):
        return True
    msg = str(exc).lower()
    daily_markers = [
        "per-day",
        "per day",
        "per_day",
        "daily limit",
        "daily quota",
        "requests per day",
        "requests_per_day",
    ]
    if any(marker in msg for marker in daily_markers) or re.search(r"\brpd\b", msg):
        return True
    if re.search(r"per[ _-]?minute|\brpm\b", msg):
        return False
    return "resource_exhausted" in msg or bool(
        "quota" in msg and re.search(r"\b(?:daily|days?)\b", msg)
    )


def is_fatal_error(exc: Exception) -> bool:
    """Check if exception is a fatal config or authentication error."""
    if isinstance(exc, DailyQuotaExceeded):
        return False
    if isinstance(exc, FatalScoringError):
        return True
    if isinstance(
        exc,
        (
            litellm.exceptions.AuthenticationError,
            litellm.exceptions.NotFoundError,
            litellm.exceptions.PermissionDeniedError,
        ),
    ):
        return True
    status_code = getattr(exc, "status_code", None)
    if status_code in (401, 403, 404):
        return True
    msg = str(exc).lower()
    if any(
        k in msg
        for k in [
            "missing gemini api key",
            "missing api key",
            "invalid api key",
            "not_found",
            "is no longer available",
        ]
    ):
        if not any(trans in msg for trans in ["503", "429", "timeout"]):
            return True
    return False


def classify_error_type(exc: Exception) -> str:
    """Classify transient error type."""
    if isinstance(exc, litellm.exceptions.RateLimitError):
        return "rate_limit_429"
    if isinstance(exc, litellm.exceptions.ServiceUnavailableError):
        return "service_unavailable_503"
    if isinstance(exc, litellm.exceptions.Timeout):
        return "timeout"
    if isinstance(exc, (litellm.exceptions.APIConnectionError, ConnectionError)):
        return "connection_error"
    if isinstance(exc, (ValueError, json.JSONDecodeError)):
        return "invalid_json"
    msg = str(exc).lower()
    if "429" in msg:
        return "rate_limit_429"
    if "503" in msg:
        return "service_unavailable_503"
    if "timeout" in msg:
        return "timeout"
    if "json" in msg:
        return "invalid_json"
    return "transient_error"


def _http_status_suffix(exc: Exception) -> str:
    status = getattr(exc, "status_code", None)
    if type(status) is int and 100 <= status <= 599:
        return f" (HTTP {status})"
    return ""


def build_scoring_prompt(
    listing: Listing,
    resume_text: str,
    profile_yaml_text: str,
    experience_years: float = DEFAULT_EXPERIENCE_YEARS,
    primary_stack: str = DEFAULT_PRIMARY_STACK,
    target_roles: str = DEFAULT_TARGET_ROLES,
) -> str:
    """Construct strict scoring prompt with static prefix first for prefix caching."""
    exp_str = f"{experience_years:g}"
    return f"""You are an IT recruiting evaluator scoring job listings for the candidate.
Your task is to objectively evaluate how well the job listing at the end matches the candidate's verified profile and resume.

### RULES & CONSTRAINTS:
1. Strict source of truth: compare ONLY against the candidate's verified experience in the resume and profile. NEVER invent or assume skills, tools, or years of experience.
2. Scoring rubric (0.0 to 10.0 scale):
   - skills_match (0.0 - 10.0):
     * 9.0 - 10.0: Strong match with candidate's primary stack ({primary_stack}).
     * 7.0 - 8.5: Matches primary language/framework, but lacks secondary required tools (e.g., Docker, dbt, Snowflake).
     * 4.0 - 6.5: Partial skill match; core stack differs or missing multiple essential technologies.
     * 0.0 - 3.5: Minimal or no relevant technical overlap.
   - experience_fit (0.0 - 10.0):
     * The candidate has ~{exp_str} years of experience (Mid-to-Senior level).
     * 8.0 - 9.5: Candidate meets or exceeds the required experience level (Junior, Mid, Regular ~0-5 years) — fully capable of executing the work. Exceeding requirements is a positive fit, never a disqualifier.
     * 7.0 - 8.0: Senior level (~5+ years) where candidate's ~{exp_str} years is a close stretch.
     * 1.0 - 3.0: Lead / Principal / Director (>8-10 years) where candidate lacks required depth.
   - role_fit (0.0 - 10.0):
     * 8.0 - 10.0: Core target engineering roles ({target_roles}), regardless of junior/regular level.
     * 6.0 - 7.5: Adjacent technical delivery or cloud roles.
     * 0.0 - 4.0: Unrelated specializations (Frontend, Mobile, QA, Sales, Management).
   - gaps: Array of strings representing specific required technologies, tools, or domain experience that the candidate lacks.
   - reason: Exactly one concise sentence explaining the score and key match/gap factor.
3. You must respond with a SINGLE valid JSON object ONLY. No markdown wrapper, no conversational preamble, no trailing text.

Expected JSON format:
{{
  "skills_match": 8.0,
  "experience_fit": 9.0,
  "role_fit": 8.5,
  "gaps": ["Docker"],
  "reason": "Strong Python skills and exceeds experience requirements; minor gap in Docker."
}}

### CANDIDATE RESUME (Source of Truth):
{resume_text}

### STRUCTURED PROFILE:
{profile_yaml_text}

### JOB LISTING TO EVALUATE:
Title: {listing.title}
Company: {listing.company}
Location: {listing.location} (Remote: {listing.remote})
Work Type: {listing.work_type or "Not specified"}
Salary: {listing.salary or "Not specified"}
Description:
{listing.description}

Respond with a single JSON object only.
"""


def _parse_and_validate_score_json(raw_text: str) -> dict[str, Any]:
    """Parse raw LLM response text and validate required fields and ranges."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.MULTILINE)
        cleaned = re.sub(r"\s*```$", "", cleaned, flags=re.MULTILINE)
        cleaned = cleaned.strip()

    data = json.loads(cleaned)
    if not isinstance(data, dict):
        raise ValueError("Response is not a JSON object")

    required_numeric = ["skills_match", "experience_fit", "role_fit"]
    for key in required_numeric:
        if key not in data:
            raise ValueError(f"Missing required numeric field: '{key}'")
        try:
            val = float(data[key])
            if not (0.0 <= val <= 10.0):
                raise ValueError(f"Field '{key}' ({val}) is out of range 0.0 - 10.0")
            data[key] = round(val, 2)
        except (TypeError, ValueError) as e:
            raise ValueError(f"Invalid value for '{key}': {e}")

    if "score" in data:
        try:
            raw_score = float(data["score"])
            if not (0.0 <= raw_score <= 10.0):
                raise ValueError(f"Field 'score' ({raw_score}) is out of range 0.0 - 10.0")
        except (TypeError, ValueError) as e:
            if "out of range" in str(e):
                raise
            raise ValueError(f"Invalid value for 'score': {e}")

    # Deterministic weighted composite calculation: (0.4 * skills_match) + (0.3 * role_fit) + (0.3 * experience_fit)
    data["score"] = round(
        (0.4 * data["skills_match"]) + (0.3 * data["role_fit"]) + (0.3 * data["experience_fit"]),
        2,
    )

    if "gaps" not in data or not isinstance(data["gaps"], list):
        raise ValueError("Missing or invalid 'gaps' array")
    data["gaps"] = [str(g).strip() for g in data["gaps"] if str(g).strip()]

    if "reason" not in data or not isinstance(data["reason"], str) or not data["reason"].strip():
        raise ValueError("Missing or empty 'reason' string")
    data["reason"] = data["reason"].strip()

    return data


def _execute_completion(
    call_kwargs: dict[str, Any],
    num_retries: int = 3,
    retry_backoff: float = 2.0,
    rate_limiter: Optional[RateLimiter] = None,
) -> Any:
    """Execute litellm.completion with throttling and exponential backoff on transient errors."""
    if rate_limiter is None:
        rate_limiter = RateLimiter()
    last_exc = None
    for attempt in range(num_retries + 1):
        rate_limiter.wait()
        try:
            return litellm.completion(**call_kwargs)
        except Exception as e:
            last_exc = e
            if is_daily_quota_error(e):
                raise DailyQuotaExceeded(
                    f"Provider daily quota reached{_http_status_suffix(e)}."
                ) from None
            if is_fatal_error(e):
                raise
            if attempt < num_retries:
                sleep_sec = retry_backoff * (2**attempt)
                time.sleep(sleep_sec)
    if last_exc:
        raise last_exc


def _invoke_completion_with_validation(
    model: str,
    prompt: str,
    temperature: Optional[float] = 0.0,
    seed: Optional[int] = 42,
    num_retries: int = 3,
    retry_backoff: float = 2.0,
    prompt_version: str = "v1.1",
    rate_limiter: Optional[RateLimiter] = None,
) -> tuple[dict[str, Any], int, int, float]:
    """Execute completion call with exponential retry for 503/429 and 1 retry on malformed JSON."""
    if rate_limiter is None:
        rate_limiter = RateLimiter()
    messages = [{"role": "user", "content": prompt}]
    total_prompt_tokens = 0
    total_completion_tokens = 0
    total_cost = 0.0

    call_kwargs: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "response_format": {"type": "json_object"},
        "drop_params": True,
    }
    if temperature is not None:
        call_kwargs["temperature"] = temperature
        call_kwargs["allowed_openai_params"] = ["temperature"]
    if seed is not None:
        call_kwargs["seed"] = seed

    # Attempt 1
    resp = _execute_completion(
        call_kwargs=call_kwargs,
        num_retries=num_retries,
        retry_backoff=retry_backoff,
        rate_limiter=rate_limiter,
    )

    if hasattr(resp, "usage") and resp.usage:
        total_prompt_tokens += getattr(resp.usage, "prompt_tokens", 0) or 0
        total_completion_tokens += getattr(resp.usage, "completion_tokens", 0) or 0
    try:
        cost = litellm.completion_cost(completion_response=resp)
        if cost:
            total_cost += float(cost)
    except Exception:
        pass

    raw_text = resp.choices[0].message.content or ""

    try:
        score_data = _parse_and_validate_score_json(raw_text)
        score_data["model"] = model
        score_data["prompt_version"] = prompt_version
        return score_data, total_prompt_tokens, total_completion_tokens, total_cost
    except Exception:
        retry_kwargs = {
            **call_kwargs,
            "messages": [
                *messages,
                {
                    "role": "user",
                    "content": "Please return only a valid JSON object matching the requested schema.",
                },
            ],
        }
        retry_resp = _execute_completion(
            call_kwargs=retry_kwargs,
            num_retries=num_retries,
            retry_backoff=retry_backoff,
            rate_limiter=rate_limiter,
        )

        if hasattr(retry_resp, "usage") and retry_resp.usage:
            total_prompt_tokens += getattr(retry_resp.usage, "prompt_tokens", 0) or 0
            total_completion_tokens += getattr(retry_resp.usage, "completion_tokens", 0) or 0
        try:
            cost = litellm.completion_cost(completion_response=retry_resp)
            if cost:
                total_cost += float(cost)
        except Exception:
            pass

        raw_retry_text = retry_resp.choices[0].message.content or ""
        score_data = _parse_and_validate_score_json(raw_retry_text)
        score_data["model"] = model
        score_data["prompt_version"] = prompt_version
        return score_data, total_prompt_tokens, total_completion_tokens, total_cost


def score_listing(
    listing: Listing,
    resume_text: str,
    profile_yaml_text: str,
    model: str,
    temperature: Optional[float] = 0.0,
    seed: Optional[int] = 42,
    prompt_version: str = "v1.1",
    num_retries: int = 3,
    retry_backoff: float = 2.0,
    redact_terms: Optional[list[str] | str] = None,
    experience_years: float = DEFAULT_EXPERIENCE_YEARS,
    primary_stack: str = DEFAULT_PRIMARY_STACK,
    target_roles: str = DEFAULT_TARGET_ROLES,
    rate_limiter: Optional[RateLimiter] = None,
) -> tuple[dict[str, Any], int, int, float]:
    """
    Score a single listing using cloud LLM via LiteLLM.
    Transient errors retry automatically with exponential backoff.
    DailyQuotaExceeded propagates immediately; fatal config/auth errors abort.
    """
    safe_resume = redact_contact_info(resume_text, redact_terms=redact_terms)
    safe_profile = redact_contact_info(profile_yaml_text, redact_terms=redact_terms)
    prompt = build_scoring_prompt(
        listing=listing,
        resume_text=safe_resume,
        profile_yaml_text=safe_profile,
        experience_years=experience_years,
        primary_stack=redact_contact_info(primary_stack, redact_terms=redact_terms),
        target_roles=redact_contact_info(target_roles, redact_terms=redact_terms),
    )

    try:
        return _invoke_completion_with_validation(
            model=model,
            prompt=prompt,
            temperature=temperature,
            seed=seed,
            num_retries=num_retries,
            retry_backoff=retry_backoff,
            prompt_version=prompt_version,
            rate_limiter=rate_limiter,
        )
    except DailyQuotaExceeded:
        raise
    except Exception as exc:
        if is_fatal_error(exc):
            raise FatalScoringError(
                f"Check scoring credentials and model configuration{_http_status_suffix(exc)}."
            ) from None
        raise


def run_scoring(
    db_path: Path = DEFAULT_DB_PATH,
    limit: Optional[int] = None,
    config_path: Path = Path("config.yaml"),
    profile_path: Path = Path("data/profile.yaml"),
    resume_path: Path = Path("data/resume.md"),
) -> None:
    print("=== Job Search LLM Scoring Run ===")
    print(f"Database: {db_path}")

    init_db(db_path)
    # One-off migration check to fix any previously malformed 'scored' listings
    migrate_bad_scored_listings(db_path=db_path)

    cfg = load_scoring_config(config_path, profile_path=profile_path)
    prompt_version = cfg["prompt_version"]
    model = cfg.get("model", "gemini/gemini-3.5-flash-lite")
    num_retries = cfg.get("num_retries", 3)
    retry_backoff = cfg.get("retry_backoff", 2.0)
    max_attempts = cfg.get("max_attempts", 3)
    temperature = cfg.get("temperature", 0.0)
    seed = cfg.get("seed", 42)
    requests_per_minute = cfg.get("requests_per_minute", 12)
    redact_terms = cfg.get("redact_terms", [])
    experience_years = cfg.get("experience_years", DEFAULT_EXPERIENCE_YEARS)
    primary_stack = cfg.get("primary_stack", DEFAULT_PRIMARY_STACK)
    target_roles = cfg.get("target_roles", DEFAULT_TARGET_ROLES)
    max_batch = limit if limit is not None else cfg["max_listings_per_run"]

    resume_text = load_text(resume_path)
    profile_yaml_text = load_text(profile_path)
    rate_limiter = RateLimiter(requests_per_minute=requests_per_minute)

    unscored = fetch_passed_unscored_listings(
        prompt_version=prompt_version,
        max_attempts=max_attempts,
        limit=max_batch,
        db_path=db_path,
    )
    skipped_max_attempts = count_skipped_max_attempts(
        prompt_version=prompt_version,
        max_attempts=max_attempts,
        db_path=db_path,
    )

    print(
        f"Found {len(unscored)} passed listing(s) to score "
        f"(model: {model}, prompt_version: {prompt_version})."
    )
    if not unscored:
        if skipped_max_attempts > 0:
            print(
                f"Notice: {skipped_max_attempts} listing(s) skipped because they exceeded max attempts ({max_attempts})."
            )
        print("No passed listings require scoring.")
        return

    scored_count = 0
    failed_count = 0
    total_prompt_tokens = 0
    total_completion_tokens = 0
    total_cost = 0.0

    for idx, listing in enumerate(unscored, start=1):
        print(
            f"[{idx}/{len(unscored)}] Scoring '{listing.title}' ({listing.company})...",
            end=" ",
            flush=True,
        )
        try:
            score_data, p_tokens, c_tokens, cost = score_listing(
                listing=listing,
                resume_text=resume_text,
                profile_yaml_text=profile_yaml_text,
                model=model,
                temperature=temperature,
                seed=seed,
                prompt_version=prompt_version,
                num_retries=num_retries,
                retry_backoff=retry_backoff,
                redact_terms=redact_terms,
                experience_years=experience_years,
                primary_stack=primary_stack,
                target_roles=target_roles,
                rate_limiter=rate_limiter,
            )
            # Only set status to 'scored' on valid parsed score
            save_score(source=listing.source, id=listing.id, score_data=score_data, db_path=db_path)
            scored_count += 1
            total_prompt_tokens += p_tokens
            total_completion_tokens += c_tokens
            total_cost += cost
            print(f"done! (Score: {score_data['score']}/10 via {score_data['model']})")
        except DailyQuotaExceeded as e:
            print(f"\n[DAILY QUOTA EXCEEDED] {e}")
            print("Stopping scoring run gracefully. Remaining listings left untouched.")
            break
        except Exception as e:
            if is_fatal_error(e):
                print("\n[FATAL ERROR] Aborting scoring for the current listing.")
                if isinstance(e, FatalScoringError):
                    raise
                raise FatalScoringError(
                    f"Check scoring credentials and model configuration{_http_status_suffix(e)}."
                ) from None

            # Transient error: mark only this listing as failed, keep status 'passed'
            failed_count += 1
            err_type = classify_error_type(e)
            diagnostic = f"Scoring failed{_http_status_suffix(e)}."
            record_scoring_failure(
                source=listing.source,
                id=listing.id,
                error_text=diagnostic,
                error_type=err_type,
                db_path=db_path,
            )
            print(f"failed! ({err_type}: {diagnostic}) - listing status remains 'passed'")

    print("\nScoring Summary:")
    print(f"  Successfully scored: {scored_count}")
    print(f"  Transient failures:  {failed_count}")
    if skipped_max_attempts > 0:
        print(f"  Skipped (>{max_attempts} failed attempts): {skipped_max_attempts}")
    print(
        f"  Tokens used:         {total_prompt_tokens + total_completion_tokens} (prompt: {total_prompt_tokens}, completion: {total_completion_tokens})"
    )
    if total_cost > 0.0:
        print(f"  Estimated cost:      ${total_cost:.5f}")


def main() -> None:
    limit = None
    args = sys.argv[1:]
    if "--limit" in args:
        idx = args.index("--limit")
        if idx + 1 < len(args):
            limit = int(args[idx + 1])
    run_scoring(limit=limit)


if __name__ == "__main__":
    main()
