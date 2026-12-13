# Backlog

## Now
- [ ] ENG-009 Documentation consistency. Completion requires review of the reconciled documents and passing hosted CI.

## Next
- [ ] SEC-F01 Historical candidate data exposure remediation. Confirm the affected Git references and copies privately, then obtain approval for any cleanup and verify the outcome.
- [ ] SEC-F02 Remove hardcoded candidate facts. Derive claims and search terms from approved inputs, preserve configurable preferences, and verify any ranking impact.
- [ ] SEC-F03 Minimize candidate information sent to cloud LLM providers. Compare scores and explanations on synthetic fixtures before replacing resume and profile text, and document provider retention assumptions.
- [ ] SEC-F04 Sanitize exceptions at the future reusable scoring service boundary. Use synthetic markers to verify caller-visible errors, tracebacks, and persistence exclude raw payloads.
- [ ] SEC-F05 Harden untrusted listing handling and prompt injection resistance. Add mocked tests for prompt boundaries, bounded inputs and outputs, strict response types, safe terminal rendering, and collector redirects and response limits.
- [ ] SEC-F06 Verify GitHub secret scanning, push protection, and Dependabot alerts. Run approved secret and dependency vulnerability scanners and record coverage, limitations, and remediation.

### v0.3 — Reliable data pipeline

- [ ] DATA-001 Add identity regression tests for distinct jobs with the same company and title, cross-source ID collisions, empty descriptions, URL case sensitivity, and duplicates.
- [ ] DATA-002 Add a safe versioned migration to source-qualified identity in storage, deduplication, digest links, and tracking. Verify backup and restore with legacy and WAL fixtures.
- [ ] DATA-003 Refresh changed listings. Test score invalidation when scoring inputs change and preservation of tracking history.
- [ ] DATA-004 Define freshness ordering, last-seen and verified state, and stale or expired behavior. Implement garbage collection for listings older than 30 days after identity and backup/restore safeguards. Define retention for tracked listings and duplicate links before deleting rows.
- [ ] DATA-005 Improve hard eligibility rules. Distinguish explicit Poland/EU eligibility from generic remote or uncertain eligibility.
- [ ] COL-001 Cover outages, partial success, failed saves, cooldown recovery, and malformed inputs. Split `company_boards.py` behind a small common collector contract after regression tests exist.
- [ ] COL-002 Measure collector performance after outage and partial-success coverage. Introduce bounded asyncio concurrency if measurements show a benefit. Preserve source rate limits, failure isolation, and persistence correctness.

## Later
- [ ] add Airbitenow
- [ ] consider adding erecuiter, toptal, teamtailor
- [ ] Evaluate Python 3.15 compatibility when critical dependencies officially support it. Verify locked installs and the full test suite before changing the supported baseline.

### v0.5 — Automated assistant and deployment

- [ ] Improve CLI help and configuration validation.
- [ ] Evaluate standalone CLI packaging and the simplest repeatable deployment approach, including Docker or Docker Compose if useful.
- [ ] Add email or Telegram digest delivery for explicitly configured destinations and reviewed content.

## Ideas (not decided)
- Lightweight Machine Learning alternative for local scoring (e.g. embeddings + cross-encoder / semantic similarity or scikit-learn classifier for fast, zero-cost ranking without running slow LLMs on CPU)
- handle mulitjob functionality - architecture
- simple UI, create frontend, use FastAPI for backend
- introduce agentic part to look for job sources
- how about embeddings? should i introduce them?

## Done
- [x] ENG-008 Release versioning. Maintainer-approved policy and procedure verified by hosted CI in PR #9. Release preparation and publication require separate approval.
- [x] ENG-007C Architectural Decision Records. Initial inventory and statuses approved by the maintainer and verified by hosted CI in PR #8.
- [x] ENG-007B Current architecture documentation. Documented actual data flow, module responsibilities, trust boundaries, and known technical debt. Merged in PR #7 and verified by hosted CI on master.
- [x] ENG-007A Product vision and strategic roadmap. Approved by the maintainer and verified by hosted CI in PR #6.
- [x] ENG-006 Reproducible dependencies. Verified by hosted CI in PR #5.
- [x] ENG-005 Security and privacy audit. Reviewed and hosted CI verified in PR #4. Follow-up remediation and scanning are tracked separately.
- [x] ENG-004 Git workflow and branch protection. Merged in PR #3. Verified classic protection on master with the GitHub Actions `test` check enforced for everyone. Detailed settings require authenticated verification.
- [x] ENG-003 Automated code quality with Ruff. Merged in PR #2 and verified by CI on master.
- [x] ENG-002 Continuous integration with GitHub Actions, pytest, and coverage
- [x] ENG-001 Engineering baseline audit, reproducible coverage, and a mocked two-run pipeline regression test
- [x] Remove bulk updates from `agent.track set` and keep single-listing updates and previews
- [x] Deduplicate remote listings with near-identical descriptions across sources before LLM scoring
- [x] Add README.md, describe how to use agent
- [x] make match easier to identify and write in CLI - maybe id or short name?
- [x] Delete Hacker News collector from code, tests, and documentation
- [x] Switch to cloud-only LLM scoring (removed slow local CPU Ollama setup)
- [x] Add company_boards collector (Greenhouse, Lever, Ashby, SmartRecruiters)
