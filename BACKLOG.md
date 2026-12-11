# Backlog

## Now
- [ ] ENG-006 Reproducible dependencies. In progress pending hosted CI verification.

## Next
- [ ] SEC-F01 Historical candidate data exposure remediation. Confirm the affected Git references and copies privately, then obtain approval for any cleanup and verify the outcome.
- [ ] SEC-F02 Remove hardcoded candidate facts. Derive claims and search terms from approved inputs, preserve configurable preferences, and verify any ranking impact.
- [ ] SEC-F03 Minimize candidate information sent to cloud LLM providers. Compare scores and explanations on synthetic fixtures before replacing resume and profile text, and document provider retention assumptions.
- [ ] SEC-F04 Sanitize exceptions at the future reusable scoring service boundary. Use synthetic markers to verify caller-visible errors, tracebacks, and persistence exclude raw payloads.
- [ ] SEC-F05 Harden untrusted listing handling and prompt injection resistance. Add mocked tests for prompt boundaries, bounded inputs and outputs, strict response types, safe terminal rendering, and collector redirects and response limits.
- [ ] SEC-F06 Verify GitHub secret scanning, push protection, and Dependabot alerts. Run approved secret and dependency vulnerability scanners and record coverage, limitations, and remediation.
- [ ] ENG-007 Architecture documentation
- [ ] ENG-008 Release versioning
- [ ] ENG-009 Documentation consistency
- [ ] Use source-qualified listing identity in deduplication, digest links, and tracking. Cover same-title jobs, ID collisions, empty descriptions, and URL case sensitivity. Add a versioned migration and verify backup and restore with legacy and WAL fixtures.
- [ ] Refresh changed listings and define freshness ordering. Test score invalidation on scoring-input changes and preservation of tracking history.
- [ ] Cover collector outages, partial success, failed saves, and cooldown recovery.
- [ ] Garbage collection for listings older than 30 days. Define retention for tracked listings and duplicate links before deleting rows. Do this after source-qualified identity and backup and restore verification.
- [ ] collect job_postings parallel with asyncio. Do this after collector outage and partial-success tests.
- [ ] company_boards.py is one monolith, split into smaller scripts. Do this after collector outage and partial-success tests.
- [ ] deploy solution to production, make it stand alone CLI, container?
- [ ] CLI does not have help, what are the flags?

## Later
- [ ] mail or telegram digest
- [ ] add Airbitenow
- [ ] consider adding erecuiter, toptal, teamtailor

## Ideas (not decided)
- Lightweight Machine Learning alternative for local scoring (e.g. embeddings + cross-encoder / semantic similarity or scikit-learn classifier for fast, zero-cost ranking without running slow LLMs on CPU)
- handle mulitjob functionality - architecture
- simple UI, create frontend, use FastAPI for backend
- introduce agentic part to look for job sources
- how about embeddings? should i introduce them?

## Done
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
