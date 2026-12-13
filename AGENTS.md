# job_search_agent

Personal agent that finds IT jobs, contracts and clients for user. 
MVP, personal use only. Keep it simple.

## Source of truth
- data/resume.md is the only source of profile. Never invent skills or experience.
- Search keywords and titles are generated from profile.yaml.
- Scoring compares each listing against profile.yaml and the resume text.
- Backlog is in BACKLOG.md; work only on items in Now unless I say otherwise.

## Product governance
- [VISION.md](docs/VISION.md) defines product goals, principles, and boundaries.
- [ROADMAP.md](docs/ROADMAP.md) defines strategic milestones and release acceptance criteria.
- [BACKLOG.md](BACKLOG.md) defines approved implementation tasks.
- Consult the vision and roadmap before proposing architectural or functional changes.
- Keep functionality consistent with the approved product vision.
- Obtain maintainer approval before changing strategic priorities.

## Architecture

- Consult [ARCHITECTURE.md](docs/ARCHITECTURE.md) before proposing structural changes.
- Preserve established boundaries unless an approved task changes them.
- Update the architecture documentation when implementation changes invalidate it.
- Distinguish current behavior from intended future architecture.
- Consult relevant [ADRs](docs/adr/README.md) before proposing significant architectural changes. Respect accepted decisions and identify conflicts in the plan.
- Propose a new ADR for a significant architectural choice or change. Obtain explicit maintainer approval before accepting or superseding a decision.

## Target
- Roles: AI / Solutions Engineer, data engineering, Python, cloud (Azure/AWS).
- Work types: employment, B2B contracts, freelance, direct clients.
- Location: Poland or remote (EU).

## Stack
Python 3.14, SQLite, requests, LiteLLM (provider-neutral), PyYAML, python-dotenv, pytest, uv.

## Pipeline
0. Extract a structured profile.yaml from resume.md (skills with years, roles,
  domains, certifications, languages, seniority, achievements). I review it by hand.
1. Collect listings (2-3 sources via API/RSS)
2. Rule-based filter (location, work type, keywords)
3. LLM scoring 0-10, JSON output: score, skills_match, experience_fit, role_fit,
   gaps (list), reason (one line)
4. Store in SQLite (status: new / shortlisted / applied / replied / rejected)
5. Daily digest of top matches (terminal first, email/Telegram later)
Later: outreach draft generation for shortlisted items only.

## Rules
- Small modules, minimal dependencies, no over-engineering.
- Config in config.yaml, secrets in .env (never commit; both in .gitignore).
- Rule-based filter first; call the LLM only for listings that pass.
- Cache results; never score the same listing twice.
- Cheap model for scoring (configurable in config.yaml), stronger model only for drafting.
- Respect site terms: prefer official APIs/RSS over scraping.
- Human in the loop: the agent never sends applications or messages on its own.
- Write a pytest test for each module.
- Commit after each working step with a clear message.

## Working style
- Plan first, code after I approve.
- One pipeline step per session. Show the diff and how to run it.
- Ask before adding a new dependency.
- Update uv.lock with dependency changes and validate with `uv lock --check` and `uv sync --locked` before committing.
- Keep updated README.md file.
- Curate BACKLOG.md file.
- Synchronize master with a fast-forward before branching. Use one approved backlog task per feature branch and never implement feature work directly on master.
- Keep changes small and focused. Preserve unrelated user changes. Run local Ruff checks and tests before committing.
- Create a pull request for completed tasks and verify CI before recommending a merge. Obtain explicit maintainer approval before merging.
- Never bypass CI or branch protection or force-push master.
- Never commit secrets, private configuration, candidate profiles, or production databases.
- See CONTRIBUTING.md for branch names, PR review, and local commands.

## Releases

- Maintain Unreleased in [CHANGELOG.md](CHANGELOG.md) for user-relevant changes.
- Keep the current version for routine backlog tasks. Follow [RELEASING.md](docs/RELEASING.md) for approved release work and keep project metadata and the generated lock consistent.
- Obtain explicit maintainer authorization before creating, moving, or deleting release tags or publishing GitHub Releases.
