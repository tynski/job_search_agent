# ADR-0002 Retain SQLite as primary persistence

- Status: Accepted
- Original decision date: Unknown
- Recorded on: 2026-12-12

## Context

Listings, scores, tracking, and operational timestamps need durable local storage and queryable relationships. The project serves one user through a local process.

## Decision

Use SQLite as the primary store for these records. Treat safe migrations, backup and restore, and consistent listing identities as engineering work in their own right.

## Alternatives

Retrospective analysis:
- JSON or flat files reduce database setup but require application-managed querying, coordination, and safe updates.
- PostgreSQL offers server-side concurrency and operational features with more setup, access controls, and backup management.
- A managed database delegates some operations but introduces network access, service cost, and another data boundary.

## Consequences

SQLite keeps deployment local and supports transactions and indexes. The application still needs to design safe concurrent writes, schema evolution, recovery, and application-level references.

## Current implementation

The listing primary key is `(source, id)`. Some application references use bare IDs. Schema changes rely on additive initialization and older repair helpers. File-copy backups have no verified WAL or concurrent-write restore guarantee. DATA-001 through DATA-004 cover identity, migrations, refresh, and retention.

## Reconsideration conditions

Revisit after measuring write contention, recovery requirements, or a proposed multi-user or hosted deployment that SQLite cannot reasonably support.

## References

- [Roadmap technology strategy](../ROADMAP.md#12-technology-strategy-and-decision-gates)
- [Current persistence](../ARCHITECTURE.md#9-persistence)
- [Backlog](../../BACKLOG.md)
