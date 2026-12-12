# ADR-0009 Prefer local CLI execution and defer deployment infrastructure

- Status: Accepted
- Original decision date: Unknown
- Recorded on: 2026-12-12

## Context

The maintainer can run and review the current application locally. Added schedulers, services, and interfaces create operational and privacy obligations.

## Decision

Keep the local CLI as the primary interface for this phase. Evaluate Docker and Docker Compose as optional deployment approaches in v0.5. FastAPI and a local dashboard remain candidates for v0.7. Introduce infrastructure when a concrete operating or usability need justifies it.

## Alternatives

Retrospective analysis:
- Local Python and uv have low setup overhead, with the user responsible for the local runtime and invocation.
- A containerized CLI can improve portability and isolation, with images, mounts and secrets to manage.
- A long-running service supports unattended operation and needs scheduling, health, and recovery policies.
- A web or distributed deployment can serve different workflows, with added network exposure and operational complexity.

## Consequences

The CLI keeps the local trust boundary and debugging path simple. Scheduling, portability, isolation and richer review workflows may need a later deployment or interface choice.

## Current implementation

Commands run from the source tree against local SQLite. The repository has no scheduler, container configuration, API service, or dashboard implementation.

## Reconsideration conditions

Revisit when repeated manual runs are unreliable, target environments are difficult to support, or observed isolation or usability needs outweigh the introduced operational burden.

## References

- [Current runtime](../ARCHITECTURE.md#4-runtime-and-deployment)
- [Roadmap deployment and interface options](../ROADMAP.md#12-technology-strategy-and-decision-gates)
- [Backlog](../../BACKLOG.md)
