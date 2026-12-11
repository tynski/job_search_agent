# Backlog

## Now
- [ ] ENG-005 Security and privacy audit. In progress pending hosted CI verification.
- [ ] ENG-004 Git workflow and branch protection. In progress.

## Next
- [ ] ENG-006 Reproducible dependencies
- [ ] ENG-007 Architecture documentation
- [ ] ENG-008 Release versioning
- [ ] ENG-009 Documentation consistency
- [ ] Use source-qualified listing identity in deduplication, digest links, and tracking. Cover same-title jobs, ID collisions, empty descriptions, and URL case sensitivity. Add a versioned migration and verify backup and restore with legacy and WAL fixtures.
- [ ] Refresh changed listings and define freshness ordering. Test score invalidation on scoring-input changes and preservation of tracking history.
- [ ] Cover collector outages, partial success, failed saves, and cooldown recovery.
- [ ] Garbage collection for listings older than 30 days. Define retention for tracked listings and duplicate links before deleting rows. Do this after source-qualified identity and backup and restore verification.
- [ ] collect job_postings parallel with asyncio. Do this after collector outage and partial-success tests.
- [ ] company_boards.py is one monolith, split into smaller scripts. Do this after collector outage and partial-success tests.
- [ ] Derive candidate claims and search terms from approved inputs. Test the cloud prompt, retry payload, and stored errors for sensitive data.
- [ ] Evaluate a minimized, reviewed scoring representation on synthetic candidate fixtures before replacing resume and profile text. Compare scores and explanations and document provider retention assumptions.
- [ ] Harden untrusted listing handling. Add mocked tests for prompt boundaries, bounded inputs and outputs, strict response types, safe terminal rendering, and collector redirects and response limits.
- [ ] Verify GitHub secret scanning, push protection, and Dependabot alert settings with maintainer access. Assess historical candidate data exposure privately and obtain separate approval for cleanup.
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
