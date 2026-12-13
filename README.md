# Job Search Agent

A lightweight, personal automation tool that discovers, filters, scores, and tracks IT job opportunities, freelance contracts, and client projects matching a candidate's profile.

The agent helps a single user review listings against a resume and reviewed profile. The user controls all applications and recruiter contact.

## How It Works

Prepare and review `data/profile.yaml` separately. The pipeline initializes SQLite, collects listings, filters new rows, detects duplicates, scores eligible rows with the configured cloud model, and prints a ranked terminal digest. By default, the database is `data/jobs.db` relative to the working directory. Manual tracking is a separate command.

See the [pipeline sequence and implementation details](docs/ARCHITECTURE.md#7-end-to-end-data-flow).

## Requirements

- **Python**: `>=3.14,<3.15`. Development and CI use `3.14.11` from `.python-version`.
- **uv**: `0.13.10`.
- **Operating System**: Linux. Hosted validation runs on Ubuntu.

---

## Installation

Install the project's uv version with the [Astral installer](https://docs.astral.sh/uv/getting-started/installation/) if it is missing. Have a compatible CPython 3.14.11 interpreter available on your PATH before syncing. If uv selects a different interpreter, pass the path to the exact interpreter with `uv sync --locked --python /path/to/python3.14`. If the pinned uv release cannot download that patch, install it from [Python.org](https://www.python.org/downloads/release/python-31411/) or a matching [Python Build Standalone release](https://github.com/astral-sh/python-build-standalone/releases/tag/20261208).

```bash
curl -LsSf https://astral.sh/uv/0.13.10/install.sh | sh
git clone https://github.com/tynski/job_search_agent.git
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
# Example for the Gemini route
GEMINI_API_KEY=your_gemini_api_key_here
```

Use the credentials required by the configured LiteLLM model route. Availability, quotas, pricing, and data handling depend on the provider and account. See [Gemini API keys](https://ai.google.dev/gemini-api/docs/api-key) and [LiteLLM providers](https://docs.litellm.ai/docs/providers).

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
| **`filter.work_type.allowed`** | Accepted work-type substrings (e.g., `b2b`, `employment`, `permanent`, `contract`, `freelance`). |
| **`filter.work_type.allow_missing`** | When `true`, listings that do not specify a work type are not rejected. |
| **`filter.exclude.titles`** | Job title terms that trigger immediate rejection (e.g., `lead`, `manager`, `sales`, `intern`). |
| **`filter.exclude.keywords`** | Terms in the title or description that trigger rejection. |
| **`filter.salary.min_pln`** | Minimum monthly salary in PLN. Set to `0` to disable. This check skips missing or unparseable PLN salary text. |
| **`scoring.model`** | LiteLLM model identifier for cloud scoring (default: `gemini/gemini-3.5-flash-lite`). |
| **`scoring.temperature`** | Sampling temperature requested from the provider. The default is `0.0`. Results can vary. |
| **`scoring.seed`** | Seed requested from the provider (default: `42`). |
| **`scoring.num_retries`** | Maximum retries with exponential backoff for completion failures other than fatal errors or daily quota exhaustion (default: `3`). |
| **`scoring.retry_backoff`** | Exponential backoff base in seconds (default: `2.0`). |
| **`scoring.requests_per_minute`** | Rate limit for LLM API calls including retries (default: `12`). |
| **`scoring.max_listings_per_run`** | Maximum eligible listings selected per scoring run (default: `20`). |
| **`scoring.max_attempts`** | Stored scoring failure limit per listing (default: `3`). |
| **`scoring.prompt_version`** | Version recorded with scores and checked when selecting passed rows. Changing it does not automatically rescore rows already marked `scored`. |
| **`scoring.top_n_digest`** | Default number of listings displayed in the terminal digest. |
| **`scoring.redact_terms`** | Extra case-insensitive strings (e.g., your name) redacted from resume, profile, and text rubric inputs before sending to the LLM. |
| **`scoring.experience_years`** | Years used in the rubric. Config overrides the profile value, with a built-in fallback. |
| **`scoring.primary_stack`** | Technical stack used in the rubric. Defaults to a built-in value. |
| **`scoring.target_roles`** | Target roles used in the rubric. Config overrides profile roles, with a built-in fallback. |

The examples are starting points. Runtime loaders do not read them automatically. Review filter location and work-type rules before running the pipeline. A remote flag or text match does not establish work eligibility in Poland or the EU.

### 3. Candidate profile and resume

The resume is the source for verified candidate facts. The reviewed YAML profile also holds search preferences. Profile roles and skills augment built-in filter terms, and the scoring prompt uses both files. The extractor and scoring configuration still supply some built-in values. Review generated content against your resume before scoring.

Place your resume at `data/resume.md` in the checkout and generate the profile:

```bash
uv run --locked python -m src.extract_profile
```

This rewrites `data/profile.yaml`. Alternatively, start from the fictional example:

```bash
mkdir -p data
cp profile.example.yaml data/profile.yaml
```

Replace fictional facts with verified information and set your own search preferences.

### 4. Privacy & Personal Data

Keep private credentials, configuration, candidate files, databases, SQLite sidecars, and backups out of Git. The configured cloud provider receives the resume and profile after contact redaction, rubric inputs, and listing data. Career history can still identify a candidate. See the [security and privacy guide](docs/SECURITY_AND_PRIVACY.md) for what leaves the machine, local file protection, and exposure response.

### 5. Company Boards (Public ATS Boards)

The company-board collector supports public JSON boards on Greenhouse, Lever, Ashby, and SmartRecruiters. Add approved boards under `companies:` in `config.yaml`:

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

Company boards apply the configured location rules and share a cooldown of 12 hours by default (`collectors.company_boards.cooldown_hours`). Pass `--force` to bypass this cooldown. The standalone collector can also select `justjoin_it` or `nofluffjobs`.

---

## Usage

### Limited pipeline run

Run the pipeline with up to five eligible listings selected for scoring. This makes live collector requests and can make billable LLM requests, including retries.

```bash
uv run --locked python -m agent.run --limit 5
```

### Full Pipeline Run

Run the pipeline using the configured scoring batch limit:

```bash
uv run --locked python -m agent.run
```

### CLI Command Reference

| Command | Options | Purpose | Example |
| :--- | :--- | :--- | :--- |
| `agent.run` | `--limit <N>`<br>`--db <path>` | Runs collection, filter, dedup, scoring, and digest end-to-end. | `uv run --locked python -m agent.run --limit 10` |
| `agent.collect` | `[db_path]` `[--source SOURCE]` `[--force]` | Collects from all sources by default. Force bypasses the company-board cooldown. | `uv run --locked python -m agent.collect --source company_boards` |
| `agent.filter` | `[db_path]` | Applies rule-based filter to `new` listings. | `uv run --locked python -m agent.filter` |
| `agent.dedup` | `[db_path]` | Compares normalized descriptions and word shingles before scoring. Defaults to remote listings. | `uv run --locked python -m agent.dedup` |
| `agent.score` | `--limit <N>` | Scores passed listings with configured LLM. | `uv run --locked python -m agent.score --limit 10` |
| `agent.digest` | `--top <N>` | Displays top scored actionable opportunities in ASCII table. | `uv run --locked python -m agent.digest --top 15` |
| `agent.track stats` | Global `--db <path>` | Prints counts of listings across all tracking statuses. | `uv run --locked python -m agent.track stats` |
| `agent.track find` | `query`, global `--db <path>` | Searches listings by company, title, or ID snippet. | `uv run --locked python -m agent.track find "Example Corp"` |
| `agent.track list` | `--status <status>`, `--limit <N>`, global `--db <path>` | Lists tracked listings filtered by status (`new`, `shortlisted`, `applied`, `replied`, `rejected`). | `uv run --locked python -m agent.track list --status shortlisted` |
| `agent.track set` | `<listing_id> <status> [--note "..."] [--dry-run]` | Updates one listing or previews the update with `--dry-run`. Pass `--db <path>` before `set` to use a different database. | `uv run --locked python -m agent.track set job-123 applied --note "Sent CV"` |
| `src.extract_profile` | *(none)* | Parses `data/resume.md` to `data/profile.yaml`. | `uv run --locked python -m src.extract_profile` |

Run runtime commands from the repository root. Unless overridden by a supported database argument, they use `data/jobs.db`. Put `agent.track --db <path>` **before** the subcommand. The scoring and digest entry points use the default DB and accept optional `--limit N` and `--top N`, respectively. The digest defaults to `scoring.top_n_digest` (10 with no override). Profile extraction uses fixed paths under the checkout.

Only `agent.run`, `agent.collect`, and `agent.track` provide argparse `--help`. Other entry points may execute their normal action if invoked with `--help`.

### Collection order and score reuse

The pipeline filters rows with processing status `new`. Deduplication can mark eligible rows `duplicate` before scoring. The scorer selects up to the batch limit from eligible `passed` rows, ordered by collection time. Repeated collection skips existing rows, so collection time does not indicate last verification. Existing `scored` rows remain available for the digest. A prompt version change alone does not rescore them. See [scoring eligibility](docs/ARCHITECTURE.md#12-scoring).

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
- **`reason`**: Model-generated rationale requested as a concise sentence.
- **Actionable Filtering**: Any listing marked as `applied`, `replied`, or `rejected` via `agent.track set` is automatically excluded from future digest displays.
- **Leaderboard Ranking vs. Freshness**: While the scoring step prioritizes evaluating the *most recently collected offers* first, the digest table displays the *highest-scoring offers overall* (`ORDER BY score DESC`). This produces an evolving leaderboard that automatically refreshes after every run whenever a newly evaluated offer earns a top match score.

---

## Troubleshooting

| Issue | Cause | Resolution |
| :--- | :--- | :--- |
| Fatal scoring error | The selected model route or credentials may be invalid. | Review `scoring.model` and the provider's credential requirements. |
| Temporary provider failure | The scorer retries with exponential backoff. | Review the provider status and the retry settings. An exhausted per-listing failure is recorded. Daily quota classification stops scoring for the run. |
| Invalid scoring response | The output failed parsing or validation. | The scorer issues one corrective retry for parsing or validation failures. If it still fails, the listing normally remains `passed` with a recorded diagnostic. |
| Zero listings pass | Location, work type, exclusions, or inclusion terms can reject a row. | Check `filter.location`, `filter.work_type`, and `filter.exclude` in `config.yaml`, and review the profile's role and skill terms. |

## Limitations

- Collection integrates with JustJoinIT, NoFluffJobs, and supported ATS boards over HTTP. Requests cover limited result sets. Review current source terms and permitted access.
- Match scores are heuristic and can vary by model and input. Review eligibility, source details, and explanations before acting.
- The [architecture risks](docs/ARCHITECTURE.md#17-technical-debt-and-architectural-risks) cover identity, refresh, recovery, and other outstanding work.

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
├── docs/                    # Vision, roadmap, architecture, and guides
├── config.example.yaml      # Configuration template
├── profile.example.yaml     # Fictional profile template
├── .env.example             # Environment variables template
├── uv.lock                  # Resolved dependencies and artifact hashes
└── pyproject.toml           # Dependency declarations and tool settings
```

### Continuous Integration and Local Tests

See [CONTRIBUTING.md](CONTRIBUTING.md) for branch naming, pull requests, and the maintainer-approved merge workflow.

GitHub Actions uses the pinned Python and locked dependencies to run Ruff and the complete test suite on Ubuntu for pushes to `master` and pull requests targeting `master`. Any failed check fails the job. The Actions log shows the coverage report, including missing lines and branches.

Use the [local validation commands](CONTRIBUTING.md#validate-and-commit) to reproduce the checks. The suite uses synthetic listings, temporary SQLite databases, and mocked collector and LLM calls.

ENG-001 recorded 86 passing tests, 86.9% line coverage, and 67.2% branch coverage across `agent/` and `src/`.

---

## Project Direction

- [Product vision](docs/VISION.md) defines the product goals, principles, and boundaries.
- [Strategic roadmap](docs/ROADMAP.md) defines milestones and release acceptance criteria.
- [Current architecture](docs/ARCHITECTURE.md) describes the implemented pipeline, storage, and component boundaries.
- [Architectural decision records](docs/adr/README.md) explain significant choices, trade-offs, and reconsideration conditions.
- [Backlog](BACKLOG.md) tracks approved implementation tasks and their status.

See the [changelog](CHANGELOG.md) for user-relevant changes and the [release guide](docs/RELEASING.md) for versioning, upgrade, and rollback.
