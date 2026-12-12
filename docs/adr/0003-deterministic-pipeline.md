# ADR-0003 Use a deterministic pipeline with LLM-assisted scoring

- Status: Accepted
- Original decision date: Unknown
- Recorded on: 2026-12-12

## Context

Hard eligibility checks, duplicate handling, and persistence need repeatable behavior. Semantic comparison can help explain why a role fits, while model requests add cost and variability.

## Decision

Use explicit orchestration for collection, filtering, deduplication, scoring, and digest generation. Apply hard constraints before paid scoring and use an LLM where semantic interpretation helps. Reuse an evaluation while its relevant inputs remain valid.

## Alternatives

Retrospective analysis:
- Fully rule-based evaluation lowers cost and is straightforward to test, with limited semantic nuance.
- LLM-first scoring can assess richer context but spends money on ineligible or duplicate listings.
- Autonomous orchestration adapts its actions but expands side effects, variability, and review burden.
- Hybrid ranking can add value if evaluation shows a measurable improvement. It remains a v0.4 option.

## Consequences

Deterministic orchestration keeps costs and side effects easier to track and supports focused regression tests. Model outputs remain variable and need validation.

## Current implementation

Filtering and description matching precede LiteLLM scoring. Eligibility rules are coarse. Existing score reuse does not invalidate already-scored rows on a prompt version or input change. DATA-003 and DATA-005 cover invalidation and eligibility.

## Reconsideration conditions

Revisit ranking or orchestration when labelled evaluation shows a repeatable gain in relevance, cost, or reliability and the change preserves hard constraints and bounded side effects.

## References

- [Vision principles](../VISION.md#5-product-principles)
- [Current workflow](../ARCHITECTURE.md#7-end-to-end-data-flow)
- [Current scoring](../ARCHITECTURE.md#12-scoring)
- [v0.4 ranking](../ROADMAP.md#7-v04--intelligent-ranking)
- [Backlog](../../BACKLOG.md)
