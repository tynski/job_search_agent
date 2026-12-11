# Product vision

Status: Approved

Last reviewed: 2026-12-11

Related: [Roadmap](ROADMAP.md) · [Backlog](../BACKLOG.md) · [Security and privacy](SECURITY_AND_PRIVACY.md)

## 1. Vision

Build a privacy-conscious, self-hostable personal career intelligence agent that continuously discovers, evaluates, prioritizes and tracks relevant professional opportunities, learns from explicit user feedback, and supports informed career decisions while keeping the user in control.

The project begins as a personal job-search assistant for technology professionals. Its long-term value is not the number of listings collected or the sophistication of its AI, but the quality of opportunities surfaced and the time and effort saved in making career decisions.

## 2. Problem and value proposition

Professional opportunities are fragmented across job boards, employer career pages, recruitment channels and client networks. Listings are frequently duplicated, stale, geographically ambiguous or poorly matched to a candidate. Manual searching consumes time, and generic recommendations rarely reflect the person's actual experience, preferences and priorities.

The agent should consolidate relevant opportunities into a trustworthy, actionable view. It should reduce repetitive work, explain why opportunities are relevant, distinguish facts from assumptions, and help the user decide what to pursue. It must not pretend to know employer intentions or guarantee employment outcomes.

## 3. Target user and scope

The initial product serves one maintainer and one candidate. The initial search scope is technology work, including AI and solutions engineering, data engineering, Python and cloud roles, in Poland or with explicit eligibility to work remotely from Poland or the relevant European location. These are configurable search preferences, not assumptions about a candidate's verified qualifications.

Supported opportunity categories should grow to include employment, B2B contracts, freelance projects and direct client engagements. Opportunities that are not conventional job listings may require different evaluation and tracking models. Start with demonstrated needs rather than assuming every category is already supported.

Multi-user operation, public hosting and commercial SaaS are outside the v1.0 scope unless separately approved.

## 4. Core capabilities

| Capability | Intended outcome |
| --- | --- |
| Candidate knowledge | A reviewed representation of verified experience, skills and achievements, with separately configurable goals and preferences. |
| Opportunity discovery | Relevant listings from supported, authorized sources; new source suggestions with provenance and human approval. |
| Data quality | Stable source-qualified identities, controlled deduplication, refresh and lifecycle management, preserved tracking history. |
| Eligibility | Clear distinction between eligible, ineligible and uncertain location, work authorization, contract and other hard constraints. |
| Evaluation and ranking | Evidence-based comparison with candidate facts and search strategy, understandable reasons, gaps, uncertainties and predictable costs. |
| Opportunity management | Shortlisting, notes, application outcomes and follow-up history, without automatic external actions. |
| Personalized assistance | Multiple search strategies, explicit feedback, preference refinement and optional user-approved outreach drafts. |
| Career intelligence | Evidence-backed observations about recurring skills, opportunity trends and gaps, with source coverage and uncertainty disclosed. |
| Reliable delivery | Scheduled local runs, concise actionable digests, operational visibility and a clear recovery process. |
| User experience | A practical CLI first, followed by a lightweight local dashboard if it adds value. |

## 5. Product principles

1. **User control.** The user approves candidate facts, preferences, strategic changes and all application or outreach actions. The system may draft and recommend but must not send applications or messages autonomously.
2. **Evidence before inference.** Candidate claims come from the approved resume and reviewed profile. Job requirements come from source evidence. Unknown information stays unknown; inferred facts are labelled and not silently promoted to verified facts.
3. **Relevance before volume.** A small, fresh and actionable shortlist is more useful than thousands of loosely related results. Hard constraints are evaluated before expensive ranking, with uncertain eligibility surfaced separately.
4. **Explainability.** Recommendations identify relevant evidence, gaps and uncertainty. Scores are decision support, not objective probabilities of hiring or proof of suitability.
5. **Privacy by default.** Keep private data local where practical, minimize cloud disclosure, protect logs and storage, and make provider use visible. Contact redaction does not guarantee anonymity. Never commit personal files or credentials.
6. **Reliability and recoverability.** Preserve opportunity identities and tracking history; make failures visible; support safe retries, backups and recovery. No silent data loss.
7. **Measured intelligence.** Compare ranking approaches with labelled examples and user feedback. Add ML, embeddings or agentic tools only when they demonstrate a benefit over simpler baselines.
8. **Simplicity and portability.** Prefer a small modular application, minimal dependencies, provider-neutral boundaries and an incremental development process. Introduce infrastructure only for a demonstrated need.
9. **Responsible source access.** Prefer official APIs and permitted public sources, respect access conditions and rate limits, and treat external content as untrusted.
10. **Cost awareness.** Cache reusable work, enforce configurable request and cost limits, and expose usage. New features should justify their operational complexity and cost.

## 6. Autonomy boundaries

| Activity | Policy |
| --- | --- |
| Collect from approved sources, filter, deduplicate, rank and produce local digests | May run automatically within configured budgets and constraints. |
| Discover possible new sources and suggest preferences or strategy changes | May propose; user approves before persistent changes or activation. |
| Generate outreach messages, application drafts or resume suggestions | May draft using verified facts; user reviews and decides whether to use them. |
| Send messages, submit applications, alter externally visible profiles or make commitments | Not permitted autonomously. |
| Change verified candidate facts, credentials, security settings or delete tracked history | Requires explicit user authorization and appropriate safeguards. |

External listings and model outputs never grant permission to execute commands, read arbitrary files or invoke external actions. Any future agentic feature must have a narrow purpose, bounded tools and budget, traceable results and regression tests.

## 7. Success measures

Measure usefulness with representative synthetic fixtures and a private, user-reviewed evaluation set. Do not publish personal evaluation data. Establish a baseline before changing ranking; report the sample size, source mix and strategy. The following are proposed targets, not current performance claims.

| Measure | Definition / proposed direction |
| --- | --- |
| Time saved | Weekly time spent discovering and triaging opportunities compared with the user's manual baseline; target a meaningful reduction (initial hypothesis: at least 50%). |
| Shortlist precision | Fraction of the top 10 recommendations marked relevant by the user; initial target >= 80% on a representative evaluation sample. |
| Eligibility errors | Clearly ineligible listings incorrectly promoted to the actionable digest; target zero in the agreed regression suite. |
| Discovery and freshness | Relevant opportunities from approved sources, age and last verification; monitor coverage and delays without maximizing raw volume. |
| Data integrity | No known identity collisions, silent tracking loss or failed restore in the agreed regression and recovery tests. |
| Reliability | Successful scheduled runs divided by expected runs over a defined period; initial target >= 95% over 30 days, with visible failures and degraded runs reported separately. |
| Cost | Requests and estimated provider cost per run and month; stay within user-approved budgets. |
| Actionability | Shortlisted opportunities, user decisions and useful outcomes; use as feedback, not a guarantee of application or interview success. |

Targets and evaluation methods may be revised with maintainer approval once baseline measurements are available.

## 8. Non-goals

- Autonomous applications, recruiter contact, mass outreach or fabricated candidate qualifications.
- Scraping that bypasses access controls or violates source conditions.
- Collecting the entire job market or optimizing for listing volume alone.
- A universal hiring probability, employment guarantee or opaque automated career decision-maker.
- Multi-tenant SaaS, enterprise integrations, distributed microservices or a complex agent orchestration platform without demonstrated need.
- Replacing user judgement or collecting unrelated personal data.

## 9. Product governance

The maintainer owns product priorities, accepts milestones and approves changes to this vision. The roadmap defines outcomes and gates; the backlog contains executable work. Architecture documentation and decision records describe technical choices and trade-offs, not new product commitments. Changes in scope, autonomy or privacy boundaries require explicit review.
