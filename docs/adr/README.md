# Architectural decision records

An architectural decision record (ADR) explains a significant choice, why it was made, and when to revisit it. The [vision](../VISION.md) sets product goals and boundaries, the [roadmap](../ROADMAP.md) sets the sequence and release gates, and the [backlog](../../BACKLOG.md) tracks approved implementation work. The [architecture guide](../ARCHITECTURE.md) describes the implementation. An accepted ADR records a choice and does not by itself schedule or implement changes.

## When to write an ADR

Use an ADR for architectural boundaries, persistence or identity models, security and privacy policy, external integrations, dependency management strategy, deployment, significant domain models, autonomy boundaries, or major reliability and operational trade-offs. Routine fixes, package patch upgrades, and decisions within an existing boundary can use the normal PR description.

## Review and maintenance

1. Copy the [template](TEMPLATE.md), assign the next unused four-digit ID, and add an index entry. Start with **Proposed**. Identify related decisions, unresolved trade-offs, and backlog items.
2. Review the proposal in a PR. The maintainer approves it as **Accepted** or declines it as **Rejected**. Record the review date and update the index. Keep a rejected record when its rationale explains why an option was set aside.
3. When a reconsideration condition is met, propose a new ADR. After the maintainer accepts the replacement, mark the older record **Superseded**, cross-link both records, and update the index. Keep the older decision and rationale available.
4. Small factual corrections and reference updates may be made in place. Use a new ADR for a material change to an accepted decision. Update the architecture guide when the implementation changes.

**Proposed** means open for decision. **Accepted** means approved direction. **Rejected** means reviewed and declined. **Superseded** means an accepted replacement takes precedence.

For retrospective records, preserve the difference between the original decision date, when evidenced, and the date the ADR was recorded or reviewed. Label newly written comparisons as retrospective analysis unless there is evidence that the alternatives were evaluated at the time.

## Index

Dates are the recorded dates for this initial set.

| ID | Decision | Status | Date | Superseded by |
| --- | --- | --- | --- | --- |
| 0001 | [Adopt an evolutionary modular monolith](0001-modular-monolith.md) | Accepted | 2026-12-12 | — |
| 0002 | [Retain SQLite as primary persistence](0002-sqlite-persistence.md) | Accepted | 2026-12-12 | — |
| 0003 | [Use a deterministic pipeline with LLM-assisted scoring](0003-deterministic-pipeline.md) | Accepted | 2026-12-12 | — |
| 0004 | [Maintain provider-neutral cloud LLM integration](0004-provider-neutral-llm.md) | Accepted | 2026-12-12 | — |
| 0005 | [Keep human control over external actions](0005-human-in-the-loop.md) | Accepted | 2026-12-12 | — |
| 0006 | [Use CPython, uv and locked dependencies](0006-reproducible-python-environment.md) | Accepted | 2026-12-12 | — |
| 0007 | [Adopt automated quality gates and PR-based development](0007-automated-quality-gates.md) | Accepted | 2026-12-12 | — |
| 0008 | [Protect candidate privacy and use verified candidate facts](0008-candidate-privacy-and-facts.md) | Accepted | 2026-12-12 | — |
| 0009 | [Prefer local CLI execution and defer deployment infrastructure](0009-cli-first-deployment.md) | Accepted | 2026-12-12 | — |
| 0010 | [Adopt source-qualified listing identity throughout the application](0010-source-qualified-listing-identity.md) | Proposed | 2026-12-12 | — |
