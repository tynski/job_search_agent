# job_search_agent

Personal agent that finds IT jobs, contracts and clients for user. 
MVP, personal use only. Keep it simple.

## Source of truth
- Use `data/resume.md` and the reviewed `data/profile.yaml` for verified candidate facts. Never invent skills or experience. Keep preferences separate from facts.
- Profile roles and skills augment built-in filter terms. Collectors have separate query defaults. Scoring uses the resume, profile, and configured rubric inputs.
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

Prepare `data/profile.yaml` from the resume separately for maintainer review. The runtime pipeline initializes SQLite, collects from JustJoinIT, NoFluffJobs, and configured ATS boards, filters new rows, deduplicates listings, scores eligible rows with the LLM, and prints a terminal digest.

- Processing `status`: `new`, `passed`, `rejected`, `duplicate`, `scored`.
- User-controlled `pipeline_status`: `new`, `shortlisted`, `applied`, `replied`, `rejected`. Manual tracking is a separate CLI interaction.

## Rules
- Small modules, minimal dependencies, no over-engineering.
- Config in config.yaml, secrets in .env (never commit; both in .gitignore).
- Rule-based filter first; call the LLM only for listings that pass.
- Reuse existing scores only while their relevant scoring inputs remain valid. Changes to scoring inputs require appropriate invalidation. The current implementation has known invalidation limitations tracked by DATA-003.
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
- Update affected documentation in the same PR. Follow the [documentation ownership guide](CONTRIBUTING.md#maintain-documentation), verify technical claims and examples, and label proposals clearly.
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
