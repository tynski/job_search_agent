# Job Search Agent

A lightweight, personal automation tool that discovers, filters, scores, and tracks IT job opportunities, freelance contracts, and client projects matching a candidate's profile.

Operating strictly with a human in the loop, the agent evaluates job listings against a verified resume and structured profile, saving candidates hours of manual searching while never submitting applications or contacting recruiters autonomously.

---

## How It Works

The agent runs as a sequential, multi-stage pipeline stored in a local SQLite database (`data/jobs.db`):

```text
 +-----------------------------------------------------------+
 | 0. Profile Preparation (data/resume.md -> profile.yaml)   |
 +-----------------------------+-----------------------------+
                               |
                               v
 +-----------------------------------------------------------+
 | 1. Collect (JustJoinIT, NoFluffJobs, company boards -> DB)|
 +-----------------------------+-----------------------------+
                               |
                               v
 +-----------------------------------------------------------+
 | 2. Rule-Based Filter (Location, Work Type, Exclusions)    |
 +-----------------------------+-----------------------------+
                               |
                               v
 +-----------------------------------------------------------+
 | 3. Duplicate Detection (Hashing & 5-gram Jaccard Dedup)   |
 +-----------------------------+-----------------------------+
                               |
                               v
 +-----------------------------------------------------------+
 | 4. LLM Scoring (LiteLLM: Gemini / Cloud LLM)              |
 +-----------------------------+-----------------------------+
                               |
                               v
 +-----------------------------------------------------------+
 | 5. Terminal Digest (Ranked matches, gaps, duplicate URLs) |
 +-----------------------------+-----------------------------+
                               |
                               v
 +-----------------------------------------------------------+
 | 6. Personal Tracking (shortlisted, applied, replied, ...)  |
 +-----------------------------------------------------------+
```

1. **Profile Preparation**: Extracts verified skills, experience, and target roles from `data/resume.md` into `data/profile.yaml`.
2. **Collection**: Fetches raw postings via public REST endpoints and deduplicates records into SQLite.
3. **Rule-Based Filter**: Fast, zero-cost pre-filtering based on location, contract type, excluded titles/keywords, minimum salary, and required profile keywords.
4. **Duplicate Detection**: By default, compares passed remote listings with the same normalized company and title. Exact normalized description matches and sufficiently similar word shingles can mark a listing as a duplicate before scoring.
5. **LLM Scoring**: Passed canonical listings are scored from 0 to 10 against the candidate's profile using LiteLLM (Google Gemini or another cloud provider), returning subscores, missing skill gaps, and a concise reason. **Scoring strictly prioritizes the freshest offers first** (ordered by collection timestamp descending).
6. **Terminal Digest**: Formats top-scored opportunities into an ASCII summary table, listing duplicate URLs and filtering out jobs you have already acted on.
7. **Personal Tracking**: Built-in CLI tool to record application statuses (`new`, `shortlisted`, `applied`, `replied`, `rejected`) and personal notes.

---

## Requirements

- **Python**: `>=3.14,<3.15`. Development and CI use `3.14.11` from `.python-version`.
- **uv**: `0.13.10`.
- **Operating System**: Linux (tested on Ubuntu 24.04 / Debian)

---

## Installation

Install the project's uv version with the [Astral installer](https://docs.astral.sh/uv/getting-started/installation/) if it is missing. Have Python 3.14.11 available on your PATH before syncing. If the pinned uv release cannot download that patch, install it from [Python.org](https://www.python.org/downloads/release/python-31411/) or a matching [Python Build Standalone release](https://github.com/astral-sh/python-build-standalone/releases/tag/20261208).

```bash
curl -LsSf https://astral.sh/uv/0.13.10/install.sh | sh
git clone <repository_url> job_search_agent
cd job_search_agent
uv sync --locked
```

If migrating from pip and keeping an existing `.venv`, deactivate it and choose a separate location before syncing:

```bash
export UV_PROJECT_ENVIRONMENT="${XDG_DATA_HOME:-$HOME/.local/share}/job-search-agent/venv"
uv sync --locked
```

Keep that environment variable set when running the commands below. For a runtime-only installation, use `uv sync --locked --no-dev` and add `--no-dev` to application `uv run` commands. Run commands from the repository root.

---

## Configuration

### 1. API Keys (`.env`)

Copy the environment template and configure your LLM provider key:

```bash
cp .env.example .env
```

Edit `.env`:
```bash
# Free API key from Google AI Studio (https://aistudio.google.com/)
GEMINI_API_KEY=your_gemini_api_key_here
```

### 2. Application Config (`config.yaml`)

Copy the example configuration:

```bash
cp config.example.yaml config.yaml
```

Key configuration sections:

| Section / Key | Description |
| :--- | :--- |
| **`filter.location.allowed_countries_and_cities`** | List of allowed location strings in lowercase (e.g., `poland`, `warszawa`, `remote`, `eu`). |
| **`filter.location.allow_any_remote`** | When `true`, any listing flagged as remote passes the location filter. |
| **`filter.work_type.allowed`** | Accepted contract types (e.g., `b2b`, `employment`, `permanent`, `contract`, `freelance`). |
| **`filter.work_type.allow_missing`** | When `true`, listings that do not specify a work type are not rejected. |
| **`filter.exclude.titles`** | Job title substrings that trigger immediate rejection (e.g., `lead`, `manager`, `sales`, `intern`). |
| **`filter.exclude.keywords`** | Description keywords that trigger rejection. |
| **`filter.salary.min_pln`** | Minimum monthly salary in PLN. Set to `0` to disable. Missing salary data is never rejected. |
| **`scoring.model`** | LiteLLM model identifier for cloud scoring (default: `gemini/gemini-3.5-flash-lite`). |
| **`scoring.temperature`** | Sampling temperature for the scoring model (default: `0.0` for deterministic, repeatable evaluation). |
| **`scoring.seed`** | Random seed passed to the LLM for reproducibility (default: `42`). |
| **`scoring.num_retries`** | Maximum exponential backoff retries for transient HTTP errors (per-minute 429, 503). |
| **`scoring.retry_backoff`** | Backoff multiplier in seconds between retries. |
| **`scoring.requests_per_minute`** | Rate limit for LLM API calls including retries (default: `12`). |
| **`scoring.max_listings_per_run`** | Maximum passed listings to evaluate per scoring run. |
| **`scoring.max_attempts`** | Threshold of transient failures after which a listing is skipped to prevent wasted quota. |
| **`scoring.prompt_version`** | Version recorded with scores and checked when selecting passed rows. Changing it does not automatically rescore rows already marked `scored`. |
| **`scoring.top_n_digest`** | Default number of listings displayed in the terminal digest. |
| **`scoring.redact_terms`** | Extra case-insensitive strings (e.g., your name) redacted from resume and profile before sending to the LLM. |
| **`scoring.experience_years`** | Candidate years of experience used in the scoring rubric (default: `4.5`). |
| **`scoring.primary_stack`** | Primary technical stack string used in the scoring rubric. |
| **`scoring.target_roles`** | Target engineering roles string used in the scoring rubric. |

> [!NOTE]
> **Listing Sources**: Collectors are currently active for JustJoinIT, NoFluffJobs, and Company Boards (Greenhouse, Lever, Ashby, SmartRecruiters). Enabling/disabling individual sources via config is slated in the roadmap.
> **Waves / Depth**: Ingesting older listings in sequential waves is currently tracked in [BACKLOG.md](BACKLOG.md).

### 3. Candidate Profile (`profile.yaml`)

Your candidate profile is the source of truth for keywords and scoring.

You can initialize it in one of two ways:

1. **Extract from Markdown Resume**:
   Place your resume markdown file at `data/resume.md` and run:
   ```bash
   uv run --locked python -m src.extract_profile
   ```
2. **Copy Example Profile**:
   ```bash
   cp profile.example.yaml data/profile.yaml
   ```

Review `data/profile.yaml` by hand to adjust your skills, years of experience, target roles, and certifications.

### 4. Privacy & Personal Data

Create the local data directory:
```bash
mkdir -p data
```

> [!IMPORTANT]
> The following items contain private candidate information or operational state and are strictly excluded via `.gitignore`:
> - `.env`
> - `config.yaml`
> - `data/` (including `data/resume.md`, `data/profile.yaml`, and `data/jobs.db`)
> - `*.db` and `*.bak` files
> 
> Never commit these files to version control.
>
> **LLM Privacy & Throttling**: The cloud provider receives the resume and profile after in-memory contact redaction, scoring preferences, and listing data. The scorer also redacts configured terms from candidate rubric text. Requests are throttled to `scoring.requests_per_minute` (default `12` RPM), and daily quota exhaustion stops the run without marking remaining listings as failed.

See [Security and privacy](docs/SECURITY_AND_PRIVACY.md) for what leaves the machine, local file protection, and exposure response.

### 5. Company Boards (Public ATS Boards)

Companies listed on Greenhouse, Lever, Ashby, or SmartRecruiters expose their public job board as JSON. Add them under `companies:` in `config.yaml`:

```yaml
companies:
  - name: "Acme AI"
    ats: "greenhouse"   # greenhouse | lever | ashby | smartrecruiters
    board_id: "acme-ai"
```

**How to find the board ID** — look at the URL of the company's careers page:

| ATS | Careers page URL | Example `board_id` |
| :--- | :--- | :--- |
| Greenhouse | `https://boards.greenhouse.io/<board_id>` | `vaulttec` from `https://boards.greenhouse.io/vaulttec` |
| Lever | `https://jobs.lever.co/<board_id>` | `leverdemo` from `https://jobs.lever.co/leverdemo` |
| Ashby | `https://jobs.ashbyhq.com/<board_id>` | `Ashby` from `https://jobs.ashbyhq.com/Ashby` |
| SmartRecruiters | `https://careers.smartrecruiters.com/<id>` | `smartrecruiters` from `https://careers.smartrecruiters.com/smartrecruiters` |

Run only this collector:

```bash
uv run --locked python -m agent.collect --source company_boards
```

Notes: at most one run per day per collector (skip with `--force` to bypass); collect uses the config's location rules (Poland or remote EU).

---

## Usage

### Quick Test Run

Run the end-to-end pipeline with a cap of 5 LLM scoring evaluations:

```bash
uv run --locked python -m agent.run --limit 5
```

### Full Pipeline Run

Execute collection, rule filtering, scoring, and digest generation:

```bash
uv run --locked python -m agent.run
```

### CLI Command Reference

| Command | Options | Purpose | Example |
| :--- | :--- | :--- | :--- |
| `agent.run` | `--limit <N>`<br>`--db <path>` | Runs collection, filter, dedup, scoring, and digest end-to-end. | `uv run --locked python -m agent.run --limit 10` |
| `agent.collect` | `[db_path]` | Fetches listings from all collectors into SQLite. | `uv run --locked python -m agent.collect` |
| `agent.filter` | `[db_path]` | Applies rule-based filter to `new` listings. | `uv run --locked python -m agent.filter` |
| `agent.dedup` | `[db_path]` | Deduplicates `passed` remote listings (hashing & 5-gram Jaccard) before scoring. | `uv run --locked python -m agent.dedup` |
| `agent.score` | `--limit <N>` | Scores passed listings with configured LLM. | `uv run --locked python -m agent.score --limit 10` |
| `agent.digest` | `--top <N>` | Displays top scored actionable opportunities in ASCII table. | `uv run --locked python -m agent.digest --top 15` |
| `agent.track stats` | `--db <path>` | Prints counts of listings across all tracking statuses. | `uv run --locked python -m agent.track stats` |
| `agent.track find` | `query`<br>`--db <path>` | Searches listings by company, title, or ID snippet. | `uv run --locked python -m agent.track find cognitiva` |
| `agent.track list` | `--status <status>`<br>`--limit <N>`<br>`--db <path>` | Lists tracked listings filtered by status (`new`, `shortlisted`, `applied`, `replied`, `rejected`). | `uv run --locked python -m agent.track list --status shortlisted` |
| `agent.track set` | `<listing_id> <status> [--note "..."] [--dry-run]` | Updates one listing or previews the update with `--dry-run`. Pass `--db <path>` before `set` to use a different database. | `uv run --locked python -m agent.track set job-123 applied --note "Sent CV"` |
| `src.extract_profile` | *(none)* | Parses `data/resume.md` to `data/profile.yaml`. | `uv run --locked python -m src.extract_profile` |

### Offer Freshness & Incremental Runs

- **Freshest-First Scoring**: When scoring passed listings, the agent queries SQLite with `ORDER BY collected_at DESC`. This prioritizes the newest offers ingested from the job boards over older backlogs.
- **Incremental & Cached**: Subsequent runs reuse rows marked `scored` and select eligible `passed` rows by collection time. A prompt version change alone leaves scored rows in place.
- **Batch Processing with `--limit N`**: Passing `--limit 10` evaluates exactly the 10 freshest unscored offers that passed your rule-based filter. On your next run with `--limit 10`, it skips those already scored and proceeds to the next 10 freshest offers.
- **Live Database Updates**: The database and digest table update dynamically on every run:
  - New postings from collectors are inserted with status `new`.
  - Rule filtering updates evaluated rows to `passed` or `rejected`.
  - Newly scored offers are assigned numeric scores, gap analysis, and reasons.
  - If a newly scored fresh offer achieves a higher match score than older listings, it immediately appears on the top digest leaderboard.

---

## Reading the Digest

When running `uv run --locked python -m agent.digest` or completing `uv run --locked python -m agent.run`, the terminal displays an ASCII table:

```text
=== Top 3 Actionable IT Job Matches (by LLM Match Score) ===
--------------------------------------------------------------------------------
#1
Score:     8.5/10 [NEW]
Title:     Senior Python Engineer
Company:   Example Corp
Location:  Remote (Warsaw)
Work:      b2b (24,000 - 28,000 PLN)
Reason:    Strong match for core Python, SQL, and AWS; lacks Snowflake data warehouse experience.
Gaps:      Snowflake, dbt
ID:        example-corp-senior-python-engineer
URL:       https://example.com/job/senior-python-engineer
--------------------------------------------------------------------------------
```

### Scoring Rubric

- **`score` (0.0 - 10.0)**: Overall weighted score:
  $$\text{score} = (0.4 \times \text{skills\_match}) + (0.3 \times \text{role\_fit}) + (0.3 \times \text{experience\_fit})$$
- **`skills_match` (0.0 - 10.0)**: Match between required listing skills and verified profile skills.
- **`experience_fit` (0.0 - 10.0)**: Alignment between listing seniority requirements and candidate years of experience.
- **`role_fit` (0.0 - 10.0)**: Alignment with candidate target roles (e.g. Solutions Engineer, Data Engineer).
- **`gaps`**: Specific technologies, tools, or domain experience mentioned in the job description that the candidate lacks.
- **`reason`**: One-line rationale summarizing the evaluation.
- **Actionable Filtering**: Any listing marked as `applied`, `replied`, or `rejected` via `agent.track set` is automatically excluded from future digest displays.
- **Leaderboard Ranking vs. Freshness**: While the scoring step prioritizes evaluating the *most recently collected offers* first, the digest table displays the *highest-scoring offers overall* (`ORDER BY score DESC`). This produces an evolving leaderboard that automatically refreshes after every run whenever a newly evaluated offer earns a top match score.

---

## Troubleshooting

| Issue | Cause | Resolution |
| :--- | :--- | :--- |
| **`404 NotFoundError`** | The model identifier in `config.yaml` is deprecated or unavailable for your API tier. | Verify available models in Google AI Studio or LiteLLM documentation (e.g., use `gemini/gemini-2.5-flash` or `gemini/gemini-3.5-flash-lite`). |
| **`429 RateLimitError` / `503 ServiceUnavailable`** | Cloud provider quota limits or temporary outages. | The agent automatically backs off and retries (`num_retries`, `retry_backoff`). If errors persist, it falls back to the configured local model. |
| **Invalid JSON from local model** | Smaller local LLMs may occasionally omit JSON formatting. | The agent validates response schema and automatically retries once. If invalid after retry, the listing is recorded as a transient failure and skipped without crashing the run. |
| **Zero listings pass filter** | Strict filter rules or missing keywords. | Check `config.yaml` exclusion titles (`exclude.titles`) and allowed locations (`filter.location`). Ensure `data/profile.yaml` contains relevant target roles and skills. |

---

## Limitations

- **Free-Tier API Quotas**: Google AI Studio free tier enforces RPM (requests per minute) and daily token ceilings. Use `--limit` to throttle batch sizes during testing.
- **Heuristic Scoring**: LLM match scores are automated estimates based strictly on text comparison. Always review listings before applying.
- **Terms of Service**: The tool uses official public candidate APIs and RSS/Algolia endpoints to ensure compliance with source platform terms. Do not alter collectors to perform aggressive scraping.

---

## Project Structure & Tests

```text
job_search_agent/
├── agent/
│   ├── collectors/          # Platform collectors (JustJoinIT, NoFluffJobs)
│   ├── collect.py           # Ingestion CLI
│   ├── config.py            # YAML & profile loaders
│   ├── digest.py            # Terminal table formatter
│   ├── filter.py            # Rule-based filter
│   ├── models.py            # Listing data classes
│   ├── run.py               # End-to-end pipeline runner
│   ├── score.py             # LiteLLM scoring & error handling
│   ├── storage.py           # SQLite migrations, persistence & queries
│   └── track.py             # Personal status tracking CLI
├── src/
│   └── extract_profile.py   # Resume markdown parser
├── tests/                   # Automated unit and integration tests
├── BACKLOG.md               # Task backlog and upcoming roadmap
├── GEMINI.md                # Project architecture & core principles
├── config.example.yaml      # Configuration template
├── profile.example.yaml     # Fictional profile template
├── .env.example             # Environment variables template
├── uv.lock                  # Resolved dependencies and artifact hashes
└── pyproject.toml           # Dependency declarations and tool settings
```

### Continuous Integration and Local Tests

See [CONTRIBUTING.md](CONTRIBUTING.md) for branch naming, pull requests, and the maintainer-approved merge workflow.

GitHub Actions uses the pinned Python and locked dependencies to run Ruff and the complete test suite on Ubuntu for pushes to `master` and pull requests targeting `master`. Any failed check fails the job. The Actions log shows the coverage report, including missing lines and branches.

Run the same checks locally from the repository root.

```bash
uv lock --check
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
LITELLM_LOCAL_MODEL_COST_MAP=True uv run --locked python -m coverage run --branch --source=agent,src -m pytest
uv run --locked python -m coverage report -m
```

To apply safe lint fixes and format files locally, run the following and review the diff before committing.

```bash
uv run --locked ruff check . --fix
uv run --locked ruff format .
```

The tests use synthetic listings, temporary SQLite databases, and mocked collector and LLM calls. The LiteLLM environment variable selects bundled model metadata. The suite can run with only tracked repository files and the installed dependencies.

ENG-001 recorded 86 passing tests, 86.9% line coverage, and 67.2% branch coverage across `agent/` and `src/`.

---

## Project Direction

- [Product vision](docs/VISION.md) defines the product goals, principles, and boundaries.
- [Strategic roadmap](docs/ROADMAP.md) defines milestones and release acceptance criteria.
- [Current architecture](docs/ARCHITECTURE.md) describes the implemented pipeline, storage, and component boundaries.
- [Architectural decision records](docs/adr/README.md) explain significant choices, trade-offs, and reconsideration conditions.
- [Backlog](BACKLOG.md) tracks approved implementation tasks and their status.

See the [changelog](CHANGELOG.md) for user-relevant changes and the [release guide](docs/RELEASING.md) for versioning, upgrade, and rollback.
