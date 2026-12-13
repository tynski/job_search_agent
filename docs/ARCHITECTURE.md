# Current application architecture

## 1. Purpose, scope and status

This guide describes the single-user job search CLI at source revision [`2670832`](https://github.com/tynski/job_search_agent/commit/267083217f7ee7b7033db3a66c8b86dfafbbf2c7). It is a reference for reviewing changes and preserving existing behavior. The final section describes possible evolution.

The [product vision](VISION.md) defines product boundaries. The [roadmap](ROADMAP.md) defines sequencing and release gates, the [backlog](../BACKLOG.md) tracks work, and the [security and privacy guide](SECURITY_AND_PRIVACY.md) describes data handling and operating precautions.

The [ADR index](adr/README.md) records decision status, rationale, and conditions for reconsideration.

## 2. Architectural drivers

The application serves one maintainer and one candidate. A local CLI and SQLite keep the operating footprint small. Filtering and deduplication precede paid scoring, and scores are stored with reasons and gaps for review. The user controls candidate facts, tracking, and external actions. Local storage, minimized disclosure where implemented, locked dependencies, and mocked regression tests support incremental development. See the [product principles](VISION.md#5-product-principles) for the approved direction.

## 3. System context

```mermaid
flowchart LR
    User["User"]
    subgraph Local["Trusted local workspace"]
      CLI["Job search agent · Python CLI"]
      Files["Candidate and configuration files"]
      DB["Local SQLite"]
    end
    subgraph External["External services · network trust boundary"]
      Boards["JustJoinIT and NoFluffJobs"]
      ATS["Employer ATS platforms"]
      LLM["Configured cloud LLM provider"]
    end
    User -->|"Commands, reviewed profile, tracking updates"| CLI
    CLI -->|"Digest and diagnostics"| User
    User -->|"Maintains"| Files
    Files -->|"Resume, profile, configuration and environment"| CLI
    CLI -->|"Generated profile"| Files
    CLI <-->|"Read and update listings, scores and tracking"| DB
    CLI -->|"Search requests"| Boards
    Boards -->|"Untrusted listings"| CLI
    CLI -->|"Configured board requests"| ATS
    ATS -->|"Untrusted postings"| CLI
    CLI -->|"Scoring prompt via LiteLLM"| LLM
    LLM -->|"Untrusted scores and explanations"| CLI
```

The maintainer operates the CLI and decides whether to apply or contact an employer. Job boards and ATS platforms receive collection requests. The configured LLM provider receives the scoring payload described below.

## 4. Runtime and deployment

The verified environment is Linux with CPython 3.14.11. The source tree is one deployment unit, invoked with `uv run --locked python -m <module>`. [Project metadata](../pyproject.toml) declares Python `>=3.14,<3.15` and the runtime dependencies Requests, LiteLLM, PyYAML, and python-dotenv. SQLite is accessed through the standard library. The locked development group adds pytest, Coverage.py, and Ruff. A runtime-only install uses `uv sync --locked --no-dev`. See [installation and migration](../README.md#installation).

The full run calls collection, filtering, deduplication, scoring, and digest functions synchronously in the same Python process. Stages open local SQLite connections as needed. The orchestrator starts no subprocesses. Profile preparation and manual tracking are separate CLI invocations. The application's external runtime integrations are HTTP job sources and the selected cloud provider. Scheduling, containers, an API, a dashboard, and a separate database service are future options in the [roadmap](ROADMAP.md).

## 5. Component architecture

```mermaid
flowchart TD
    Run["agent/run.py"]
    Collect["agent/collect.py"]
    Collectors["agent/collectors/"]
    Filter["agent/filter.py"]
    Dedup["agent/dedup.py"]
    Score["agent/score.py"]
    Digest["agent/digest.py"]
    Track["agent/track.py"]
    Models["agent/models.py"]
    Config["agent/config.py"]
    Storage["agent/storage.py"]
    Extract["src/extract_profile.py"]
    Profile["data/profile.yaml"]
    Run --> Collect & Filter & Dedup & Score & Digest & Storage
    Collect --> Collectors & Storage
    Collectors --> Models
    Collectors -->|"Company boards"| Config & Storage
    Filter --> Config & Models & Storage
    Dedup --> Config & Storage
    Score --> Config & Models & Storage
    Digest --> Config & Storage
    Track --> Storage
    Storage --> Models
    Extract -->|"Writes"| Profile
    Profile -->|"Read separately"| Config
```

| Component and entry points | Inputs, outputs, dependencies, and failure behavior |
| --- | --- |
| [`src/extract_profile.py`](../src/extract_profile.py), `main`, `extract_profile`, `save_profile` | Parses resume Markdown into a dictionary and writes YAML using PyYAML. Uses paths relative to the project root and overwrites the output file. Input and write failures propagate. |
| [`agent/run.py`](../agent/run.py), `main`, `run_pipeline` | Accepts a database path and optional scoring limit, calls the five stages and prints progress. Unhandled stage errors stop the run, with earlier commits retained. |
| [`agent/collect.py`](../agent/collect.py), `run_collection` | Selects collector instances and passes their listings to `save_listings`. Prints counts or per-collector fetch/save failures and continues. Collector construction and final database counting occur outside that per-collector handler. |
| [`agent/collectors/`](../agent/collectors), `BaseCollector.collect` | Requests and normalizes remote JSON into lists of `Listing`. Company boards also depend on configuration and storage for the cooldown and run timestamp. See the source table below. |
| [`agent/models.py`](../agent/models.py), `Listing` | Shared dataclass for normalized fields, with optional duplicate metadata and dictionary conversion. Dataclass construction supplies no domain validation or I/O. |
| [`agent/config.py`](../agent/config.py), `load_*_config`, `load_yaml`, `load_text` | Reads local YAML or text and returns dictionaries, derived keywords, or text. PyYAML safe loading and field-level conversions provide limited validation. Malformed files or incompatible types can raise. |
| [`agent/filter.py`](../agent/filter.py), `evaluate_listing`, `run_filter` | Applies rule settings to a listing, returns pass/fail and a reason, and persists the result for each new row. Configuration and write failures can stop the stage. |
| [`agent/dedup.py`](../agent/dedup.py), `run_dedup`, `deduplicate_listings_group` | Loads candidates and configuration, normalizes and compares descriptions, copies the DB file when enabled, and marks duplicate rows. Backup and write failures can propagate. |
| [`agent/score.py`](../agent/score.py), `run_scoring`, `score_listing` | Loads candidate inputs and score-eligible rows, uses LiteLLM, computes validated scores and writes outcomes. Holds retry, redaction, and error policy. Fatal failures abort, quota exhaustion stops scoring gracefully, and other caught failures are recorded by row. |
| [`agent/storage.py`](../agent/storage.py), `init_db`, `save_listings`, score/duplicate/tracking queries | Owns SQL and schema setup, converts between rows, dictionaries and listings, and commits operations. Initialization can create directories and tables even on a read-oriented path. Writes and file copies may propagate errors. |
| [`agent/digest.py`](../agent/digest.py), `print_digest`, `format_digest_table` | Gets a limit from configuration unless provided, reads actionable scores plus alternate links, and prints terminal output. Convenience parsing tolerates legacy gaps text. Configuration or query failures can propagate. |
| [`agent/track.py`](../agent/track.py), `main`, `cmd_list`, `cmd_find`, `cmd_set`, `cmd_stats` | Searches listings, previews or persists status and notes, or prints counts. Invalid status, no match, or multiple matches cause an error on `set`. Tracking identity limitations are described below. |

## 6. Source integrations

The common interface in [`base.py`](../agent/collectors/base.py) exposes a source name and `collect() -> list[Listing]`. `run_collection` runs each source sequentially and saves each returned batch. Requests use fixed HTTPS endpoints and a default 15-second timeout per request. There is no explicit collector retry loop.

| Source | Requests and normalization |
| --- | --- |
| [JustJoinIT](../agent/collectors/justjoin_it.py) | GET the candidate offers endpoint once per category, page 1 with 50 results requested. Categories are constructor defaults in the normal CLI path. The collector uses the slug as ID, maps location, remote status, employment and salary, and skips empty or repeated IDs within the batch. Non-200 or caught per-category errors are skipped. |
| [NoFluffJobs](../agent/collectors/nofluffjobs.py) | POST once per requirement, page 1 with page size 50, with Polish region and monthly PLN salary settings. Requirements are constructor defaults in the normal CLI path. Normalizes posting IDs, location, employment, salary and URL, skipping empty or repeated IDs. Non-200 or caught per-requirement errors are skipped. |
| [Greenhouse](../agent/collectors/company_boards.py#L92) | One GET per configured board with `content=true`. Reads the jobs array, maps location or office evidence, and uses the posting ID or URL. |
| [Lever](../agent/collectors/company_boards.py#L101) | One GET per board with `mode=json`. Reads a list and normalizes categories, location, workplace type and description content. Uses posting ID or URL. |
| [Ashby](../agent/collectors/company_boards.py#L111) | One GET per board requesting compensation. Reads the jobs array and maps primary and secondary locations and posting metadata. |
| [SmartRecruiters](../agent/collectors/company_boards.py#L120) | One GET per configured company with `limit=100`. Reads `content`, derives a public job link, and maps structured location, remote and employment fields. There is no continuation request for additional pages. |

Company boards use configured name, ATS vendor and board ID, with a default inter-board delay of 1.5 seconds and a default shared cooldown of 12 hours. The delay occurs after processing a non-empty board response when another board follows. `--force` on the collection CLI bypasses the cooldown. The configured location filter runs before returning listings. URL and title/company seen sets suppress duplicates within the run. All four adapters use `company:<configured name>` as their row source.

The ATS module combines request policy, dispatch, vendor-specific normalization, location policy, filtering duplicate candidates, and run metadata. Expected request errors, non-200 responses, and invalid JSON are logged and skipped. A normalization exception can escape the board loop. When the loop finishes, it records a single `company_boards` timestamp before the caller persists its batch, including when all boards return no usable results. The other collectors do not write cooldown records. There is no result-completeness record per board or per request. See COL-001 and COL-002 in the [backlog](../BACKLOG.md).

## 7. End-to-end data flow

```mermaid
sequenceDiagram
    actor User
    participant Prepare as src.extract_profile
    participant Files as Local files
    participant Run as agent.run
    participant DB as SQLite
    participant Sources as Job sources
    participant Provider as Cloud LLM
    User->>Prepare: Separate profile preparation
    Prepare->>Files: Read resume and save profile for review
    User->>Run: Start pipeline
    Run->>DB: Initialize schema
    loop Each configured collector path
        Run->>Sources: Fetch listings when eligible to run
        Sources-->>Run: Untrusted responses
        Run->>DB: ATS run timestamp if its loop completes
        Run->>DB: Read dedup index and insert new rows
    end
    Run->>Files: Read filter settings and profile keywords
    Run->>DB: Read new rows and commit passed or rejected
    Run->>Files: Copy DB main file when deduplication is enabled
    Run->>DB: Read passed candidates and scored targets
    Run->>DB: Mark matched passed rows duplicate
    Run->>DB: Check legacy scores and reset invalid rows if found
    Run->>Files: Load score settings, resume and profile
    Run->>DB: Select eligible passed rows
    loop Each eligible row within limit
        Run->>Provider: Redacted scoring payload via LiteLLM
        Provider-->>Run: Completion or failure
        alt Parsed score
            Run->>DB: Save score and mark scored
        else Recoverable failure
            Run->>DB: Record safe diagnostic and leave passed
        else Daily quota or fatal error
            Note right of Run: Quota stops scoring and allows digest. Fatal aborts run.
        end
    end
    Run->>DB: Read actionable scored rows and duplicate links
    Run-->>User: Print digest if execution reaches this stage
```

Manual tracking is a separate `agent.track` call that searches and updates tracking fields directly. Collection and filter use separate commits from scoring. Repeated runs skip duplicate inserts, filter only new rows, and normally make no new model calls for scored rows. Existing scores can still appear in the digest. Failed or interrupted work can resume from committed rows, subject to cooldown and scoring attempt limits.

## 8. Domain model and terminology

| Concept | Current representation |
| --- | --- |
| Listing and source | `Listing` dataclass plus SQLite row. `source` is a string. Employer-source labels incorporate the configured name. |
| Candidate profile and preferences | Markdown resume, YAML profile and configuration dictionaries. Extracted and hardcoded values coexist in the current structure. No independently validated candidate-facts or search-strategy object exists. |
| Eligibility | Boolean decision and optional rejection reason from the filter, with an earlier location check for company boards. Uncertainty has no separate state. |
| Duplicate and canonical listing | A duplicate is a listing row that may point to a preferred listing's bare ID. A canonical listing is another listing row, without a separate opportunity entity. |
| Match score | Validated dictionary in memory and score fields, explanation, gaps, model and prompt version in SQLite. |
| Application tracking | One current user status, status timestamp, and optional note per row. No separate application event table. |
| Collector execution | A latest-run timestamp keyed by collector name, used by company boards. |

Use **opportunity** for the broader product concept and **listing** for the current source record. A **candidate fact** is backed by the resume and reviewed profile. A **preference** controls search or evaluation. A named **search strategy** remains future work. **Freshness** describes the age or verification of a listing. The current scoring order uses collection time. **Score invalidation** is the decision to stop reusing an existing score when its relevant inputs change. DATA-003 tracks the current gap.

## 9. Persistence

The default path is `data/jobs.db` relative to the working directory. [`init_db`](../agent/storage.py#L24) creates the tables and uses `PRAGMA table_info` with additive `ALTER TABLE` statements for missing columns. The schema contains two tables.

```mermaid
erDiagram
    listings {
        TEXT source PK
        TEXT id PK
        TEXT title
        TEXT url
        TEXT description
        TEXT posted_at
        TEXT collected_at
        TEXT status
        TEXT rejection_reason
        TEXT duplicate_of
        REAL similarity_score
        REAL score
        TEXT prompt_version
        TEXT scoring_error_type
        INTEGER scoring_attempts
        TEXT pipeline_status
        TEXT status_updated_at
        TEXT notes
    }
    collector_runs {
        TEXT source PK
        TEXT last_run_at
    }
    listings }o..o{ listings : "duplicate_of matches bare id in application"
```

The two `PK` markers on `listings` form one composite key `(source, id)`. `collector_runs.source` is its own primary key. There is no foreign key between the tables. The dotted relationship shows the application lookup, where more than one row can match the same bare ID. Indexes are `idx_listings_duplicate_of` and `idx_listings_status` in addition to the primary-key indexes.

Other listing columns capture company, location, remote flag, work type, salary, three subscores, JSON gaps, reason, model, scoring time, and error text and time. `save_listings` reads a snapshot of dedup keys before its write transaction, then uses `INSERT OR IGNORE` and commits the batch. It does not update already collected rows. Filter, duplicate, score, and error writes target the composite key. Score success clears error fields and rejection reason, and leaves tracking fields and the previous attempt count intact. A scoring failure records a fixed diagnostic, error category and time and increments attempts. Tracking updates set status and timestamp and replace notes only when provided. The latest collector timestamp is written with an upsert in a separate transaction.

**Identity mismatch.** `deduplicate_listings_group` precomputes descriptions using bare IDs. `mark_listing_duplicate` targets the duplicate row by composite key, but stores the canonical row's bare ID. The digest also groups alternate links by that ID. `find_listings_by_query` prefers exact ID then searches ID, title or company with bound `LIKE` values. `set_pipeline_status_by_query` checks ambiguity before issuing an update by bare ID, so a unique title or company query can still update another row with the same ID. The CLI has no source-qualified disambiguation.

**Existing migrations and backups.** The explicit legacy tracking helper backs up the main file and fills missing or null tracking state. The tracking CLI calls `init_db` for schema setup. Each score run checks for legacy invalid scored rows, backs up the file if any qualify, and resets them to `passed`. The deduplication stage copies the DB file when enabled. These paths use `shutil.copy2` and a repeated `.db.bak` destination. Initialization uses column presence rather than a versioned migration ledger. Main-file copying has no verified snapshot or restore guarantee under concurrent writes and does not include pending WAL contents. Schema setup, backup, row transitions, and network operations do not share a transaction.

## 10. Listing lifecycle

```mermaid
stateDiagram-v2
    state "Processing status" as Processing
    state Processing {
        [*] --> new: insert
        new --> passed: passes filter
        new --> rejected: fails filter
        passed --> duplicate: description match
        passed --> scored: valid response saved
        passed --> passed: record failure
        scored --> passed: legacy score repair
    }
    state "Manual pipeline_status" as Tracking
    state Tracking {
        state "new" as TrackingNew
        state "Any valid status selected through track set" as TrackingChoice
        [*] --> TrackingNew: insert
        TrackingNew --> TrackingChoice: set
        TrackingChoice --> TrackingChoice: set again
    }
```

Tracking accepts `new`, `shortlisted`, `applied`, `replied`, or `rejected` in any order, including setting the current value again. It changes no processing status. No transition order is enforced in SQLite or application validation. Notes and timestamps describe current state rather than a history of transitions. A dry run performs lookup and schema setup without updating tracking fields. The digest displays scored rows with a non-null score, sorted by score descending. It excludes `applied`, `replied`, and tracking `rejected`, and includes ordinary new or shortlisted rows. Processing `rejected` is a different field from tracking `rejected`.

The arrows describe callers in the current pipeline. SQL setters do not enforce a general state machine. Processing rejection and duplicate marking are not reconsidered on normal reruns. There is no explicit stale, expired, last-seen or verified lifecycle state. DATA-003 and DATA-004 cover refresh, invalidation, and retention.

## 11. Filtering and deduplication

[`evaluate_listing`](../agent/filter.py#L45) checks excluded titles and keywords, location, work type, inclusion keywords, and optional salary minimum in that order. Inclusion terms come from profile roles and skills plus built-in terms. Remote rows pass location when `allow_any_remote` is enabled. Otherwise matching uses configured substrings in the location or configured remote terms in title/description. Neither result verifies legal or contractual eligibility in Poland or the EU. Work type is checked using allowed substrings, with a configurable missing-value policy. Salary compares the parsed maximum to the minimum when parsing succeeds. Missing or unparseable salary does not fail that check.

Duplicate handling acts at three points:

1. Company boards remove repeated normalized URLs or title/company pairs within one run before persistence.
2. Persistence skips an existing composite key, a matching non-empty normalized URL, or a matching non-empty normalized title/company across sources and within the same company-board source. URL normalization lowercases the entire string and removes trailing slashes. Distinct case-sensitive paths or different vacancies sharing a title can therefore be suppressed before description matching.
3. Pipeline deduplication defaults to remote-only and compares `passed` rows against `scored` targets or earlier retained candidates with the same normalized company/title. Company normalization strips recognized legal suffixes. Description normalization removes HTML tags, decodes entities, lowercases, strips punctuation, and normalizes whitespace. The comparison uses non-empty normalized text equality or Jaccard similarity over word shingles, with defaults of 5 words and 0.85 similarity. It prefers the best scored match before considering already-retained candidates. Candidates are considered by posted date, collection time, then ID, with missing dates sorted last.

Two empty shingle sets yield similarity 1.0, so descriptions that are missing or normalize to empty can yield a duplicate decision when the other criteria align. A short non-empty description produces one shingle containing all its words. A bare ID collision can replace the cached comparison data for another source. These behaviors follow from the code. Their frequency and effect on real listings have not been measured. DATA-001 and DATA-002 cover identity and duplicate regressions, and DATA-005 covers eligibility.

## 12. Scoring

[`run_scoring`](../agent/score.py#L489) reads the resume and profile as text and loads scoring options, including the model, rate, batch and retry settings, prompt version, and rubric descriptors. One cloud model is selected from configuration, with a legacy model key and a default available. The score module uses LiteLLM directly. The rubric, retry policy, output validation, and provider call live inside the scorer.

`score_listing` redacts supported contact patterns and configured terms from resume text, profile text, and text rubric descriptors. `build_scoring_prompt` combines instructions, rubric, candidate text, and listing fields in one user message. The completion requests JSON and may pass temperature and seed. Provider support for these parameters varies. No tools are attached.

The monotonic rate limiter spaces completion attempts across a run. Completion exceptions use exponential backoff up to the configured retry count unless classified as fatal or daily quota exhaustion. Invalid parsed output gets one corrective request with the original prompt and fixed instruction. The raw first response and parse exception are omitted. An unexpected response envelope can fail before the corrective parse handler.

Parsing accepts a JSON object and optionally strips Markdown fences. It requires three numeric subscores in range, a gaps list and a non-empty reason. Numeric values are coerced and gaps are converted to strings. Text lengths and evidence are not enforced. The final score is computed locally as **0.4 × skills match + 0.3 × experience fit + 0.3 × role fit**, rounded to two decimals. A supplied overall score is range-checked and replaced. A valid score is persisted with the model, prompt version, subscores, gaps and explanation. Usage and estimated cost are best-effort aggregates for listings that save successfully, so failed calls may incur costs outside the summary.

The [eligibility query](../agent/storage.py#L645) selects `passed` rows with a missing score, missing version or different prompt version, and attempts below the cap. It orders by `collected_at` descending and applies the CLI or configured limit. A scored row is excluded regardless of prompt version. There is no automatic invalidation on resume, profile, listing content, model, or rubric changes. Corrected legacy scores can re-enter via repair. The selector ignores manual tracking status. Duplicate suppression on re-ingestion is not refresh or cache invalidation.

The scorer's configuration precedence can substitute hardcoded rubric values for absent candidate data. SEC-F02 covers approved sources for candidate facts, SEC-F03 covers minimizing sent data, SEC-F04 covers sanitization at a future reusable boundary, and SEC-F05 covers untrusted inputs and outputs.

## 13. Configuration

| Input | Resolution and consumer |
| --- | --- |
| `config.yaml` | Relative to working directory in ordinary runtime commands. Stage-specific keys go through [`agent/config.py`](../agent/config.py). Missing file yields an empty dictionary. Examples illustrate explicit settings and are not loaded automatically. |
| `data/profile.yaml` | Relative to working directory for runtime. Roles and skill names contribute to filter terms. Scoring precedence for experience and roles is explicit configuration, then profile field, then built-in fallback. The primary stack uses explicit config or a built-in fallback. The full YAML text is also read for scoring. |
| `data/resume.md` | Relative to working directory for scoring. Missing file yields empty text. The extractor resolves both resume and output against the source checkout and parses Markdown headings, skills, certifications, and education. It also supplies predefined profile content. Human review is a workflow expectation. |
| `.env` and process environment | `agent.score` calls python-dotenv at import time using its default discovery and precedence. Existing environment values take precedence. Provider credentials and provider-specific variables are interpreted by LiteLLM. `LITELLM_LOCAL_MODEL_COST_MAP=True` selects bundled model metadata for validation. |
| CLI options and function defaults | `agent.run --db` and `--limit` override path and scoring batch limit. Collection exposes a positional DB path, `--source` and ATS `--force`. Tracking exposes `--db` plus subcommands. Individual functions can accept custom file paths, while CLI flag support varies. |

No centralized configuration schema validates all keys or reports missing prerequisites before a run. Successful scoring needs a provider route and credentials accepted by that provider. A usable filter generally needs explicit location and work-type rules. The optional company list must contain name, vendor, and board ID to participate. Missing, malformed and wrongly typed inputs are handled differently by each loader. [Synthetic examples](../config.example.yaml) and [profile examples](../profile.example.yaml) are tracked. [Ignore rules](../.gitignore) cover private filenames, data, and local SQLite artifacts.

## 14. Error handling and reliability

| Failure or repeat case | Actual handling |
| --- | --- |
| Public source outage or malformed page | The two general board collectors skip affected requests, including normalization failures caught at the category or requirement level. Company boards log expected fetch or JSON failures and continue with other boards. There is no persisted per-source failure result. |
| Partial results or failed save | A collected batch is saved separately per collector. An escaped collection/save exception is reported and the next collector is attempted. Company-board cooldown can be committed before successful listing persistence. |
| Invalid configuration, dedup backup or SQL failure | Many failures propagate. The top-level pipeline has no catch-all stage recovery. Committed earlier stages remain visible. |
| Authentication, invalid model, or daily quota | Fatal classification aborts the pipeline with a sanitized configuration-oriented exception. Daily quota stops scoring without incrementing attempts for the affected row. The pipeline can continue to digest existing scores after quota exhaustion. |
| Temporary rate limit, connection error, malformed completion | Completion retries are paced and backed off. Invalid parsed output gets one corrective retry. Other caught per-listing failures are recorded with a category and safe status where available. Rows remain `passed` and are skipped once the attempt cap is reached. |
| Interrupted or repeated run | Composite keys prevent repeat insertion of the same identity. Filter ignores processed rows, and already scored rows are reused. Network calls, backup writes, cooldown timestamps, and failure counters are side effects. An interruption after a response and before its score commits can cause another paid call on a later run. |

The application does not guarantee full pipeline idempotency or a transactional run. Some repeated operations are safe because they select a narrower set of rows. Coordinated concurrent writers, verified recovery, refresh semantics, and degraded-run reporting remain roadmap work. See COL-001 and DATA-002 through DATA-004.

## 15. Security and privacy boundaries

- **Local private files.** Candidate material and credentials belong in the local workspace. Ignore rules and staged-diff review reduce accidental publication. File and backup access still depends on local permissions.
- **Collectors.** Source responses and listing links are untrusted. Fixed HTTPS destinations and timeouts reduce exposure. Network policy and external input handling remain SEC-F05 work.
- **Scoring.** Contact redaction removes supported patterns. It is not anonymization. Candidate career details can remain identifying and the configured provider receives those inputs. The CLI sanitizes newly stored scoring diagnostics. Provider terms and operational retention vary by service and account.
- **Storage and backups.** SQLite contains tracking, notes, score text, and operational data. A backup can hold the same information. Bind parameters are used for listing and user query values. Backup files need the same protection as the database.
- **Git and CI.** CI uses tracked inputs, synthetic fixtures, temporary DBs, and mocked services. Its permissions are read-only and checkout credentials are not persisted.

The [security and privacy guide](SECURITY_AND_PRIVACY.md) is the detailed reference.

## 16. Testing architecture

Pytest discovers files under [`tests/`](../tests). Unit-style tests cover normalization, filtering, duplicate matching, scoring validation, contact redaction and profile parsing. Integration-style tests use temporary SQLite databases and mocked source or LiteLLM calls. [`tests/test_run.py`](../tests/test_run.py#L17) drives the pipeline twice and verifies filtering before scoring, score reuse and preserved tracking. [`test_company_boards.py`](../tests/test_company_boards.py) covers vendor normalization, expected board failures and cooldown. [`test_score.py`](../tests/test_score.py) covers retry, quota, safe diagnostics and legacy score repair, and [`test_track.py`](../tests/test_track.py) covers legacy columns, CLI updates and digest exclusion.

CI checks the uv lock, installs locked dependencies, runs Ruff lint and format checks, then measures pytest line and branch coverage over `agent` and `src`. The [ENG-007A master run](https://github.com/tynski/job_search_agent/actions/runs/48821377219) remains the historical baseline for the architecture revision above.

The [verified ENG-008 master run](https://github.com/tynski/job_search_agent/actions/runs/49101647979) at `1be080df534b221690578ea63b69a94579398ed1` passed both Ruff checks and **86 tests** on Python **3.14.11** with uv **0.13.10**. Hosted coverage reported **82% combined**. The separately measured ENG-008 results were **87.0% line** and **67.3% branch**. Test coverage does not demonstrate live-source compatibility, restore safety, correctness under concurrency, or all identity and cache edge cases. Those gaps are tracked under DATA-001 through DATA-005 and COL-001.

## 17. Technical debt and architectural risks

Risk levels reflect potential architectural impact and leave the [approved backlog order](../BACKLOG.md) in place.

| Risk | Component and evidence | Consequence and future direction |
| --- | --- | --- |
| High | Ingestion, deduplication, digest and tracking use a mixture of composite keys and bare IDs. See `save_listings`, `deduplicate_listings_group`, `fetch_duplicate_urls_map`, and `set_pipeline_status_by_query`. | Distinct rows can be dropped, compared using incorrect content, linked to the wrong listing, or updated together. Cover edge cases before migrating references consistently. **DATA-001, DATA-002**. |
| High | SQLite setup adds columns opportunistically, and `backup_database` and migration helpers copy the main file. | Recovery under WAL or concurrent writes is unverified. Introduce versioned migrations and verify snapshot and restore behavior with legacy and WAL fixtures. **DATA-002**. |
| High | Extraction and rubric assembly mix parsed data and hardcoded candidate claims. `score_listing` sends the full redacted candidate text. | Incorrect claims or unnecessary disclosure can reach scoring. Derive claims from approved inputs and evaluate minimized representations. **SEC-F02, SEC-F03**. |
| Medium | `save_listings` skips known rows, and `fetch_passed_unscored_listings` only selects passed rows. | Updates to a posting or scoring input can leave stale scores. Make refresh and invalidation explicit while preserving tracking. **DATA-003, DATA-004**. |
| Medium | Processing and tracking are separate row fields, with no expiry state or event history. Digest eligibility differs from scoring eligibility. | Retention and refresh must preserve tracking and canonical links. Define lifecycle, freshness and retention before cleanup. **DATA-003, DATA-004**. |
| Medium | Both `evaluate_listing` and company boards infer location from flags or substrings. | A remote listing can be promoted with unknown residency or work eligibility. Represent uncertainty explicitly. **DATA-005**. |
| Medium | `CompanyBoardsCollector.collect` mixes adapters and policy and records cooldown before persistence. General board collectors can silently skip a failed request. | Partial success may resemble a complete run. Test failure and cooldown behavior before separating adapters or introducing concurrency. **COL-001, COL-002**. |
| Medium | `score_listing` combines privacy, parsing and transport. Output schema checks do not establish trust in external content. | Reuse outside the CLI needs a defined sanitized failure contract and input and output bounds. **SEC-F04, SEC-F05**. |
| Medium | Configuration loaders return loosely typed mappings with differing defaults and CLI access. | Setup failures may arise after earlier writes. Align validation and CLI help as described in the existing **v0.5 CLI help and configuration validation** item. |

## 18. Intended architectural evolution

The [roadmap](ROADMAP.md) favors a modular monolith with stronger internal boundaries as needs arise. Candidate knowledge can separate verified facts from preferences. Collection can normalize source responses before an identity and lifecycle layer handles refresh. Eligibility can represent uncertainty before ranking. A reusable LLM boundary can manage bounded requests, validated responses and safe failures. Persistence can maintain identities and tracking independently of presentation and delivery. The CLI can keep using those application boundaries as additional delivery options are considered.

These are logical responsibilities within the same preferred deployment unit. For accepted decisions, open proposals, and alternatives, see the [ADR index](adr/README.md).
