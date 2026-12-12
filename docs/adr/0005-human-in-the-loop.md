# ADR-0005 Keep human control over external actions

- Status: Accepted
- Original decision date: Unknown
- Recorded on: 2026-12-12

## Context

Opportunity discovery can be automated within constraints. Applications, outreach, profile changes, and professional commitments affect the user and third parties.

## Decision

Allow discovery, filtering, deduplication, scoring, and summaries within approved constraints. The user approves candidate facts, strategy changes, applications, outreach, external profile changes, and professional commitments. Future generated material is a draft for human review. Listings and model outputs confer no permission to execute commands or initiate external actions.

## Alternatives

Retrospective analysis:
- A fully manual workflow maximizes direct control but retains repetitive discovery and triage.
- Bounded assistance automates repetitive work and leaves consequential decisions with the user.
- Unrestricted autonomous application agents increase throughput and create unacceptable risks to consent, factual accuracy, and reputation under the approved vision.

## Consequences

Recommendations can save time while accountability stays with the user. Future features must design explicit permission and review points for consequential work.

## Current implementation

The CLI discovers, evaluates, presents, and updates local tracking. Scoring receives no tool access. Drafting and bounded source discovery remain future options.

## Reconsideration conditions

Any autonomy policy change requires an explicit product-level decision by the maintainer, including review of its trust boundaries and effects on third parties.

## References

- [Vision autonomy boundaries](../VISION.md#6-autonomy-boundaries)
- [Current trust boundaries](../ARCHITECTURE.md#15-security-and-privacy-boundaries)
- [v0.6 personalized career management](../ROADMAP.md#9-v06--personalized-career-management)
