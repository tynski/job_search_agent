# Security and privacy

The job search agent is a Linux CLI for one maintainer. The main risks are accidental publication of candidate data, disclosure through cloud scoring or diagnostics, misleading external listings, and exposure of local application history. Reassess these boundaries before running the agent as a shared or hosted service.

## Sensitive data and trust boundaries

| Asset | Where it goes |
| --- | --- |
| Provider credentials | Local environment or `.env` → LiteLLM and the configured provider for authentication. |
| Resume, reviewed profile, and scoring preferences | Local files → in-memory contact and configured-term redaction → LiteLLM → the configured provider. The provider receives the resume and profile text after redaction, rubric inputs, and listing fields. |
| Search preferences and public listings | Search parameters go to the configured job sources. Responses enter the local database and selected listing fields enter scoring prompts and the digest. |
| Scores, explanations, gaps, diagnostics, notes, and application status | Stored locally in SQLite. Database backups and SQLite sidecars can contain the same information. Scores, explanations, and status may also appear in terminal output. |
| Source and tests | Tracked files go to GitHub and CI. Tests use synthetic data, temporary databases, and mocked services. |

The local candidate files and configuration are trusted inputs. Job board responses, listing links and descriptions, and model responses are untrusted. A public Git repository, terminal logs, third-party libraries, and the cloud provider are separate disclosure boundaries.

## Safeguards and limitations

- Rule filtering and score reuse reduce requests. Scoring uses rate and batch controls and passes no shell, file, or messaging tools to the model. The maintainer controls applications and outreach.
- The scorer removes supported email, phone, and profile URL patterns and configured terms from candidate text. Corrective retries use the original redacted prompt and a fixed instruction. Provider exception text is omitted from application scoring diagnostics. Existing historical records and third-party debug logging are separate concerns.
- Redaction removes matching text. Pseudonymization replaces identifiers while preserving a way to link records. Career history can still identify a candidate after contact redaction. Verify data use, retention, caching, and telemetry for the actual service and account before sending candidate data. The [Gemini API terms](https://ai.google.dev/gemini-api/terms) describe conditions that vary by service and region.
- External descriptions can influence the model even with strict instructions. Review explanations, links, and claims before acting on them. Input and output limits, stronger response validation, and minimizing candidate data are follow-up work.
- Collectors use fixed HTTPS hosts and timeouts. Redirects and external response sizes remain follow-up work. Reviewed SQLite queries bind untrusted values. Local file permissions and backup handling still matter.
- Removing files from the current tree leaves earlier commits intact. The audit found historical candidate material. The maintainer should assess exposure and authorize any history cleanup separately.

## Local configuration

Use a private working directory and restrict creation permissions before starting the agent. For example, run `umask 077` in the session that creates local files, and keep the data directory accessible only to the account running the agent. Check permissions on existing environment files, private YAML, candidate files, databases, sidecars, and backups separately. Store backups in a private location and avoid syncing them to shared locations.

Keep provider and SDK debugging, payload logging, and external telemetry disabled for private scoring. Review staged paths and diffs before pushing, even when ignore rules are present. Use fictional data in examples and tests.

## Exposure response

If a credential may have been published, notify the maintainer privately and identify the credential category and affected service. With authorization, revoke or rotate the credential first, then review provider activity and stop using the old credential. Determine affected Git refs or other storage locations without copying the value into reports. For candidate data, assess access and copies before choosing cleanup. Obtain explicit approval before rewriting history or deleting local records. Copies in forks, clones, logs, or backups may persist.

## Validate safely

```bash
uv lock --check
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
LITELLM_LOCAL_MODEL_COST_MAP=True uv run --locked python -m coverage run --branch --source=agent,src -m pytest
uv run --locked python -m coverage report -m
git diff --staged --name-only
git check-ignore -v -- .env.local resume.md jobs.db-wal jobs.sqlite3-shm
```

GitHub Actions runs the quality and test checks. GitHub secret scanning, push protection, and Dependabot alerts can complement staged-diff review. Check their repository settings with maintainer access. An approved dependency audit should scan an isolated environment using package metadata.
