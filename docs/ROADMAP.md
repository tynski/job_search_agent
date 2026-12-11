# Product and engineering roadmap

Status: Approved

Last reviewed: 2026-12-11

Related: [Vision](VISION.md) · [Backlog](../BACKLOG.md) · [Security and privacy](SECURITY_AND_PRIVACY.md)

## 1. Roadmap policy

This roadmap describes the intended progression from the functional MVP to a mature single-user personal career intelligence agent. Releases are outcome-based planning labels, not promised dates or evidence that Git tags already exist. The maintainer approves scope, priorities and release acceptance. BACKLOG.md remains the operational source of truth for individual tasks.

Deliver small vertical slices, preserve working functionality and validate each change through the approved Git workflow and CI. Advance when exit criteria are met, not simply when a list of features has been implemented. Security incidents and significant data integrity defects take precedence over feature delivery.

## 2. Milestone overview

| Milestone | Outcome | Status |
| --- | --- | --- |
| v0.1 — Functional MVP | Collect, filter, deduplicate, score, digest and track opportunities manually. | Capability achieved; formal release tag not asserted. |
| v0.2 — Engineering foundation | Repeatable development, security baseline and documented direction. | In progress; ENG-001–006 completed. |
| v0.3 — Reliable data pipeline | Trustworthy opportunity identity, lifecycle, eligibility and collection. | Planned |
| v0.4 — Intelligent ranking | Measured, explainable and privacy-conscious evaluation. | Planned |
| v0.5 — Automated assistant and deployment | Reliable scheduled operation and actionable notifications. | Planned |
| v0.6 — Personalized career management | Multiple search strategies, feedback and bounded assistance. | Planned |
| v0.7 — User experience and insights | Practical local dashboard and actionable analytics. | Planned |
| v1.0 — Mature personal product | Dependable, maintainable daily use with clear operational and privacy boundaries. | Target |

## 3. v0.1 — Functional MVP

Current capabilities: collection from JustJoinIT, NoFluffJobs and supported public employer ATS boards; resume and profile input; rule-based filtering; duplicate detection; provider-neutral cloud LLM scoring; terminal digest; SQLite tracking and notes.

The functional milestone is achieved. This is not a claim that all identity, eligibility, ranking or lifecycle behavior is reliable. Those limitations motivate the next milestones.

## 4. v0.2 — Engineering foundation

**Outcome:** A safe, repeatable and understandable environment for subsequent changes.

Completed on master as of 2026-12-11:

| Task | Result |
| --- | --- |
| ENG-001 | Test and coverage baseline, mocked two-run regression test. |
| ENG-002 | Automated GitHub Actions tests and coverage. |
| ENG-003 | Ruff linting and formatting checks. |
| ENG-004 | PR workflow and master protection with required CI check; detailed administrative settings require authenticated verification. |
| ENG-005 | Security and privacy audit, safer scoring diagnostics and retry payloads; remediation and scanning follow-ups remain open. |
| ENG-006 | uv dependency management, locked dependencies and Python 3.14.11 baseline. PR #5 merged. |

The latest verified ENG-006 hosted CI baseline is 86 passing tests, 87.0% line coverage, 82% combined line and branch coverage, and passing Ruff checks. The PR validation report also records 67.3% branch coverage.

Remaining engineering work:

- ENG-007A: Approve and version the product vision and roadmap.
- ENG-007B: Document the actual architecture, data flow, module responsibilities, trust boundaries and known technical debt.
- ENG-007C: Record significant architectural decisions, alternatives and reconsideration triggers in ADRs; label proposed versus accepted decisions.
- ENG-008: Define release versioning, changelog and release procedure; create the v0.2.0 release only after acceptance.
- ENG-009: Reconcile documentation, commands and backlog references.

Exit criteria: existing tests and CI pass; locked clean installation works; development and recovery procedures are documented; strategic documents and architecture decisions are approved; open security risks have owners and priorities and no known critical issue remains uncontained. Record release version and changelog after all gates pass.

## 5. Cross-cutting security and privacy work

Security findings are not closed by completion of the audit alone. Preserve the existing SEC-F01 through SEC-F06 backlog identifiers. Sensitive exposure investigations and remediation decisions are conducted privately, with separate approval for destructive or administrative operations.

| Follow-up | Proposed sequencing |
| --- | --- |
| SEC-F01 | Assess and contain any historical exposure promptly, before expanding disclosure or deployment. Escalate confirmed credential exposure immediately. |
| SEC-F06 | Verify available repository controls and run approved dependency/secret scans; prioritize confirmed findings during foundation work and before deployment. |
| SEC-F02 | Derive candidate facts from reviewed inputs; prerequisite for trustworthy v0.4 ranking. |
| SEC-F03 | Evaluate minimized scoring inputs and provider retention assumptions during v0.4. |
| SEC-F04 | Sanitize reusable scoring-service exceptions before API, hosted or broader integrations. |
| SEC-F05 | Address untrusted inputs, bounded processing and safe rendering in v0.3/v0.4 before increased autonomy. |

High-risk findings may interrupt this sequence. Do not publish private finding details or claim unperformed scans passed.

## 6. v0.3 — Reliable data pipeline

**Outcome:** Every recommendation is based on a traceable, current opportunity, without losing the user's tracking history.

Proposed implementation order (new DATA/COL identifiers are suggestions to reconcile with existing backlog items):

| Workstream | Scope and dependency |
| --- | --- |
| DATA-001 | Add listing identity regression tests: same-company/title distinct jobs, cross-source ID collisions, missing descriptions, URL case and duplicates. |
| DATA-002 | Introduce safe versioned migrations and verify backup/restore with legacy and WAL fixtures; migrate to source-qualified identity consistently in storage, digest and tracking. |
| DATA-003 | Implement refresh/upsert for changed listings; preserve tracking metadata and invalidate cached scores when relevant inputs change. |
| DATA-004 | Define listing lifecycle and freshness, last-seen and verified state, stale/expired behavior and safe retention; garbage collection only after recovery and identity safeguards. |
| DATA-005 | Improve hard eligibility rules; distinguish explicit Poland/EU eligibility from generic remote or uncertain eligibility; preserve uncertainty. |
| COL-001 | Cover outages, partial success, failed persistence, cooldown recovery and malformed inputs; refactor ATS collectors behind a small common contract after tests exist. |
| COL-002 | Measure collector performance and introduce bounded concurrency only if useful; preserve rate limits, isolation and persistence correctness. |

Evaluate additional sources against coverage, quality, access conditions and maintenance cost. Existing source suggestions remain candidates, not commitments.

Exit criteria: identity and tracking regression tests pass, legacy migration and restore demonstrated, changed jobs refresh safely, no known silent loss in tested failure scenarios, eligibility uncertainty is explicit, and collector health and freshness are visible. Retention does not delete tracked history without a defined policy and user authorization where required.

## 7. v0.4 — Intelligent ranking

**Outcome:** Ranking quality is demonstrably useful, explainable and affordable.

Scope:
- Replace hardcoded candidate facts with approved profile inputs (SEC-F02); distinguish facts from preferences and search strategy.
- Establish a private labelled evaluation set (initial proposal: 30–50 representative listings, including edge cases) and a synthetic regression suite. Keep candidate-specific examples out of Git.
- Compare deterministic and current LLM scoring baselines; define metrics such as precision at 10, eligibility mistakes, score stability, latency and estimated cost. Report sample size and uncertainty.
- Introduce a versioned scoring contract, strict response validation, clear evidence and gaps, input-aware cache invalidation and configurable cost/token budgets.
- Minimize sensitive data sent externally (SEC-F03); test retries, provider errors and untrusted job descriptions (SEC-F04/F05 as applicable).
- Evaluate local ML, embeddings or hybrid ranking only as experiments with measured value, not mandatory dependencies.

Exit criteria: baseline and comparison documented; a user-approved ranking acceptance threshold is met (initial precision@10 hypothesis >=80%); eligibility regression tests pass; explanations do not invent facts; score reuse and invalidation are tested; disclosure and spending remain within approved boundaries. No new ranking method is adopted solely because it is newer or more complex.

## 8. v0.5 — Automated assistant and deployment

**Outcome:** The agent can run unattended within approved boundaries and deliver a dependable daily shortlist.

Scope: improve CLI help and configuration validation; package a standalone CLI if beneficial; define scheduling, bounded retries, prevention of overlapping writers, structured sanitized logs, health/status summaries, alerting, backup/restore and cost reporting. Provide email or Telegram digest delivery only through explicitly configured destinations and reviewed content.

Docker and Docker Compose are planned deployment options, not current requirements. If adopted, use locked runtime dependencies, controlled base image, non-root execution, private mounted configuration and persistent SQLite data, a safe build context and CI smoke tests. Keep secrets and personal data out of images. Choose the simplest deployment approach based on actual operating needs; no Kubernetes or separate database service by default.

Exit criteria: repeatable setup on the target environment; safe runtime-only installation; proven restart and restore; missed/degraded runs visible; no concurrent-write corruption in tested scenarios; configured cost and privacy controls; reliable digest delivery. Initial operational target >=95% successful scheduled runs over 30 days, with failures and degraded runs reported separately; maintainer may revise the target based on a measured baseline.

## 9. v0.6 — Personalized career management

**Outcome:** The assistant supports different professional goals without mixing incompatible preferences or fabricating experience.

Scope: multiple explicit search strategies (e.g. employment, contracts, projects), per-strategy eligibility and ranking, shared canonical opportunity identity with strategy-specific evaluation, feedback and outcome tracking, configurable preferences and useful follow-up reminders. Explore direct-client discovery where source access and evidence support it. Add user-reviewed outreach drafts and narrowly bounded source-discovery assistance only if valuable.

Exit criteria: strategies are independently configurable and tested; changing one does not silently alter another; tracking remains consistent; feedback improves or meaningfully informs recommendations; drafts use verified facts; autonomous external communications remain prohibited. Any agentic tool has explicit permissions, input boundaries, budgets and traceable output.

## 10. v0.7 — User experience and insights

**Outcome:** Reviewing opportunities and understanding search performance becomes easier than with the CLI alone.

Scope: validate the need for a lightweight local dashboard; if selected, use a small API boundary (FastAPI is a candidate) and choose a frontend based on actual workflows. Support shortlist review, filtering, explanations, tracking, strategy controls and simple analytics on observed trends, skills gaps, sources and outcomes. Explain limitations in the collected data. Preserve CLI access and apply security review to any new network boundary.

Exit criteria: common review and tracking workflows are demonstrably easier; dashboard and CLI share consistent application rules; no new unintended disclosure paths; metrics are understandable and traceable; the maintainer approves the added maintenance cost.

## 11. v1.0 — Mature personal product

**Outcome:** A dependable personal tool that delivers relevant opportunities and useful career insights in everyday operation.

Exit criteria:
- Maintainer confirms recurring usefulness against the vision's agreed success metrics and a measured baseline.
- Reliable data, ranking, tracking and recovery workflows meet their milestone gates.
- Operational failures are observable, retryable where appropriate and documented; privacy and cost controls remain effective.
- No unresolved critical security or data integrity issue; remaining risks are documented and explicitly accepted.
- Fresh installation, upgrades, backup/restore and rollback are documented and tested on the supported environment.
- A stable release, changelog, user documentation and maintenance procedure exist.

v1.0 is a quality and usability milestone, not a commitment to multi-user SaaS, a particular frontend, autonomous agents or a distributed system.

## 12. Technology strategy and decision gates

| Area | Direction |
| --- | --- |
| Application structure | Modular monolith, small internal boundaries and one deployment unit by default. |
| Runtime and engineering | CPython 3.14, uv and lockfile, Ruff, pytest, coverage, GitHub Actions. Interpreter distributor is optional. Evaluate Python 3.15 only after critical dependencies support it and compatibility tests pass. |
| Persistence | SQLite; consider another database only with demonstrated concurrency, durability or deployment needs. |
| LLM integration | Provider-neutral LiteLLM boundary with validation, privacy, retries and budgets. |
| Search and ML | Deterministic filtering first; evaluate embeddings, local ML or hybrid ranking against measured baselines. No vector database by default. |
| Agentic capabilities | Bounded source discovery and drafting may be evaluated after data and ranking safeguards. No broad autonomous agent framework by default. |
| Deployment | Local CLI initially; Docker/Compose and scheduler options evaluated in v0.5. |
| Interface | CLI first; API and dashboard only after core domain behavior is stable and a user need is demonstrated. |

Technical decisions should be recorded as ADRs when accepted, including context, alternatives, consequences and conditions for reconsideration. Proposed technologies are not implicit approvals to introduce dependencies.

## 13. Governance and immediate next steps

The maintainer acts as product owner and approves strategy, scope and release decisions. Architecture and implementation reviews support that decision; Codex implements approved work according to AGENTS.md. Keep the vision relatively stable, revisit roadmap milestones on completion or significant changes, and update BACKLOG.md as implementation evolves.

Next after ENG-007A: ENG-007B (document the current architecture), ENG-007C (record approved ADRs), ENG-008/009 (release process and documentation consistency), and close v0.2 after its gates are met. Security follow-ups can take precedence. Preserve existing backlog work; assign new task IDs only after reconciling with the maintainer-approved backlog.
