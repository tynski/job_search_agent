# Backlog

## Now
- [ ] garbage collection - delete records older than 30 days
- [ ] collect job_postings parallel with asyncio
- [ ] company_boards.py is one monolith, split into smaller scripts

## Next
- [ ] Refactor all code, check tests coverage, remove sensitive information from code
- [ ] introduce CI/CD, make branch for everyfeature, add automatic tests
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
- [x] Remove bulk updates from `agent.track set` and keep single-listing updates and previews
- [x] Deduplicate remote listings with near-identical descriptions across sources before LLM scoring
- [x] Add README.md, describe how to use agent
- [x] make match easier to identify and write in CLI - maybe id or short name?
- [x] Delete Hacker News collector from code, tests, and documentation
- [x] Switch to cloud-only LLM scoring (removed slow local CPU Ollama setup)
- [x] Add company_boards collector (Greenhouse, Lever, Ashby, SmartRecruiters)
