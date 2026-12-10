"""Configuration and profile loader."""

from pathlib import Path
from typing import Any

import yaml

DEFAULT_CONFIG_PATH = Path("config.yaml")
DEFAULT_PROFILE_PATH = Path("data/profile.yaml")
DEFAULT_RESUME_PATH = Path("data/resume.md")


def load_yaml(path: Path | str) -> dict[str, Any]:
    file_path = Path(path)
    if not file_path.exists():
        return {}
    with open(file_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
        return data or {}


def load_text(path: Path | str) -> str:
    file_path = Path(path)
    if not file_path.exists():
        return ""
    return file_path.read_text(encoding="utf-8")


def extract_keywords_from_profile(profile_data: dict[str, Any]) -> list[str]:
    """Extract distinct include keywords (skills, roles) from profile.yaml."""
    keywords: set[str] = set()

    # Target roles
    for role in profile_data.get("targets", {}).get("roles", []):
        if role:
            keywords.add(role.strip())

    # Skills categories
    skills_obj = profile_data.get("skills", {})
    for category_skills in skills_obj.values():
        if isinstance(category_skills, list):
            for skill in category_skills:
                if isinstance(skill, dict) and "name" in skill:
                    raw_name = skill["name"]
                    # Extract main skill words (e.g., 'Azure (Functions...)' -> 'Azure', 'Python')
                    clean_name = raw_name.split("(")[0].strip()
                    if clean_name:
                        keywords.add(clean_name)
                    # Also include specific key items if present
                    if "ETL" in raw_name.upper():
                        keywords.add("ETL")
                    if "ML" in raw_name.upper():
                        keywords.add("ML")
                        keywords.add("Machine Learning")

    # Add core base keywords if not already present
    core = ["Python", "SQL", "Data Engineer", "Solutions Engineer", "ETL", "Azure", "AWS"]
    for c in core:
        keywords.add(c)

    # Sort descending by length so multi-word phrases match first
    return sorted(list(keywords), key=lambda k: len(k), reverse=True)


def load_filter_config(
    config_path: Path | str = DEFAULT_CONFIG_PATH,
    profile_path: Path | str = DEFAULT_PROFILE_PATH,
) -> dict[str, Any]:
    """Load merged filter configuration and include keywords."""
    config_data = load_yaml(config_path)
    profile_data = load_yaml(profile_path)

    filter_cfg = config_data.get("filter", {})
    profile_keywords = extract_keywords_from_profile(profile_data)

    return {
        "location": filter_cfg.get("location", {}),
        "work_type": filter_cfg.get("work_type", {}),
        "exclude": filter_cfg.get("exclude", {}),
        "salary": filter_cfg.get("salary", {}),
        "include_keywords": profile_keywords,
    }


def load_scoring_config(
    config_path: Path | str = DEFAULT_CONFIG_PATH,
    profile_path: Path | str = DEFAULT_PROFILE_PATH,
) -> dict[str, Any]:
    """Load scoring configuration with defaults."""
    config_data = load_yaml(config_path)
    profile_data = load_yaml(profile_path)
    scoring_cfg = config_data.get("scoring", {})
    temp_raw = scoring_cfg.get("temperature", 0.0)
    temperature = float(temp_raw) if temp_raw is not None else 0.0
    seed_raw = scoring_cfg.get("seed", 42)
    seed = int(seed_raw) if seed_raw is not None else 42

    model = scoring_cfg.get("model") or scoring_cfg.get(
        "primary_model", "gemini/gemini-3.5-flash-lite"
    )
    num_retries = int(scoring_cfg.get("num_retries", 3))
    retry_backoff = float(scoring_cfg.get("retry_backoff", 2.0))
    max_attempts = int(scoring_cfg.get("max_attempts", 3))
    requests_per_minute = float(scoring_cfg.get("requests_per_minute", 12))

    raw_redact = scoring_cfg.get("redact_terms", [])
    if isinstance(raw_redact, str):
        redact_terms = [raw_redact.strip()] if raw_redact.strip() else []
    elif isinstance(raw_redact, list):
        redact_terms = [str(t).strip() for t in raw_redact if str(t).strip()]
    else:
        redact_terms = []

    exp_raw = scoring_cfg.get("experience_years")
    if exp_raw is None:
        exp_raw = profile_data.get("candidate", {}).get("experience_years")
    experience_years = float(exp_raw) if exp_raw is not None else 4.5

    raw_stack = scoring_cfg.get("primary_stack")
    if isinstance(raw_stack, list):
        primary_stack = ", ".join(str(s).strip() for s in raw_stack if str(s).strip())
    elif raw_stack:
        primary_stack = str(raw_stack).strip()
    else:
        primary_stack = "Python, SQL, ETL, Cloud Azure/AWS, REST APIs, Pytest"

    raw_roles = scoring_cfg.get("target_roles")
    if raw_roles is None:
        raw_roles = profile_data.get("targets", {}).get("roles")
    if isinstance(raw_roles, list):
        target_roles = ", ".join(str(r).strip() for r in raw_roles if str(r).strip())
    elif raw_roles:
        target_roles = str(raw_roles).strip()
    else:
        target_roles = "Python Engineer, Solutions Engineer, Data Engineer, Applied AI, ETL"

    return {
        "model": model,
        "primary_model": model,  # Backwards compatibility
        "temperature": temperature,
        "seed": seed,
        "num_retries": num_retries,
        "retry_backoff": retry_backoff,
        "max_attempts": max_attempts,
        "max_listings_per_run": int(scoring_cfg.get("max_listings_per_run", 20)),
        "prompt_version": str(scoring_cfg.get("prompt_version", "v1.1")),
        "top_n_digest": int(scoring_cfg.get("top_n_digest", 10)),
        "requests_per_minute": requests_per_minute,
        "redact_terms": redact_terms,
        "experience_years": experience_years,
        "primary_stack": primary_stack,
        "target_roles": target_roles,
    }


VALID_ATS_VENDORS = {"greenhouse", "lever", "ashby", "smartrecruiters"}


def load_companies_config(config_path: Path | str = DEFAULT_CONFIG_PATH) -> dict[str, Any]:
    """Load companies board list, company_boards collector settings, and location filter rules."""
    config_data = load_yaml(config_path)
    raw_companies = config_data.get("companies") or []
    companies: list[dict[str, Any]] = []

    if isinstance(raw_companies, list):
        for entry in raw_companies:
            if not isinstance(entry, dict):
                continue
            name = str(entry.get("name") or "").strip()
            ats = str(entry.get("ats") or "").strip().lower()
            board_id = str(entry.get("board_id") or "").strip()
            region = str(entry.get("region") or "").strip().lower() or None
            if name and ats and board_id:
                companies.append(
                    {
                        "name": name,
                        "ats": ats,
                        "board_id": board_id,
                        "region": region,
                    }
                )

    cb_cfg = config_data.get("collectors", {}).get("company_boards", {})
    filter_cfg = config_data.get("filter", {})

    return {
        "companies": companies,
        "request_delay": float(cb_cfg.get("request_delay", 1.5)),
        "cooldown_hours": float(cb_cfg.get("cooldown_hours", 12.0)),
        "location_filter": filter_cfg.get("location", {}),
    }


def load_dedup_config(config_path: Path | str = DEFAULT_CONFIG_PATH) -> dict[str, Any]:
    """Load duplicate detection settings."""
    config_data = load_yaml(config_path)
    dedup_cfg = config_data.get("dedup") or {}
    return {
        "enabled": bool(dedup_cfg.get("enabled", True)),
        "only_remote": bool(dedup_cfg.get("only_remote", True)),
        "similarity_threshold": float(dedup_cfg.get("similarity_threshold", 0.85)),
        "shingle_size": int(dedup_cfg.get("shingle_size", 5)),
    }
