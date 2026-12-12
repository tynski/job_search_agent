# ADR-0010 Adopt source-qualified listing identity throughout the application

- Status: Proposed
- Original decision date: Pending
- Recorded on: 2026-12-12

## Context

SQLite already uses `(source, id)` as the listing primary key. Some application paths still use a bare ID for comparison, duplicate links, digest lookups, or tracking updates. A listing's origin and duplicate equivalence represent different concepts.

## Decision

Propose stable source-qualified identity throughout listing operations. Retain origin and provenance when linking equivalent listings. Prevent cross-source updates for a shared ID and preserve tracking during a verified migration and restore. Leave representation, canonical model, and migration design open until DATA-001 regression tests and DATA-002 investigation inform maintainer approval.

## Alternatives

- Bare source IDs are simple and become ambiguous when sources reuse identifiers.
- A composite source-qualified identifier preserves the existing database key and requires consistent use across internal and CLI interfaces.
- A surrogate key with source-qualified uniqueness can simplify application references and requires migration and lookup rules.
- A separate canonical opportunity model can retain all source observations and adds lifecycle and relationship complexity.

## Consequences

Consistent references would reduce accidental associations and help preserve tracking. Migration can affect legacy links, CLI lookup, and stored state. Prove backup, restore, and behavior on legacy and WAL fixtures before applying changes to real data.

## Current implementation

The composite storage key exists today. Duplicate links and some tracking and digest paths remain bare-ID based. No schema or migration change is part of this proposal.

## Reconsideration conditions

Review the alternatives after DATA-001 establishes collision and deduplication cases and DATA-002 verifies identity migration and recovery options. Record the chosen representation only after maintainer approval.

## References

- [Current persistence and identity](../ARCHITECTURE.md#9-persistence)
- [Roadmap data pipeline](../ROADMAP.md#6-v03--reliable-data-pipeline)
- [DATA-001 and DATA-002](../../BACKLOG.md)
