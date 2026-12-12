# ADR-0001 Adopt an evolutionary modular monolith

- Status: Accepted
- Original decision date: Unknown
- Recorded on: 2026-12-12

## Context

One maintainer operates a local CLI. Collection, evaluation, storage, and tracking are closely related, and they benefit from shared tooling and straightforward local execution.

## Decision

Keep one application and one default deployment unit. Clarify internal responsibilities through small, approved changes. Introduce a separate deployment unit or architectural framework only when a demonstrated requirement warrants it.

## Alternatives

Retrospective analysis:
- Preserve today's loosely separated monolith. This avoids restructuring work but leaves mixed responsibilities in place.
- Evolve a layered modular monolith. Internal interfaces can improve testability and preserve behavior migration by migration.
- Split into microservices or undertake a full Clean or Hexagonal Architecture restructure. Either can impose clearer boundaries, with substantial coordination or migration cost at the current scale.

## Consequences

Local operation and end-to-end testing stay simple. Components share process failures and resources. Boundaries rely on interfaces, review, and regression tests.

## Current implementation

The stages are synchronous Python modules. The company-board adapters and scoring transport still share files with application policy. COL-001 and SEC-F04 track narrower improvements.

## Reconsideration conditions

Revisit when a component has a demonstrated need for independent deployment, scaling, ownership, or fault isolation and a process boundary would materially help.

## References

- [Vision principles](../VISION.md#5-product-principles)
- [Roadmap technology strategy](../ROADMAP.md#12-technology-strategy-and-decision-gates)
- [Current components](../ARCHITECTURE.md#5-component-architecture)
- [Backlog](../../BACKLOG.md)
