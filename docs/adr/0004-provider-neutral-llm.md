# ADR-0004 Maintain provider-neutral cloud LLM integration

- Status: Accepted
- Original decision date: Unknown
- Recorded on: 2026-12-12

## Context

Cloud models vary in capability, cost, and retention. The application needs a configurable model within its local scoring workflow.

## Decision

Retain LiteLLM as the current shared interface for cloud model calls. Configure the model and provider route. Isolate provider-specific transport and failure concerns within the application when reuse or testability justifies it.

## Alternatives

Retrospective analysis:
- Direct provider SDKs expose native behavior and may reduce dependencies for one provider, but integrations diverge as providers are added.
- A custom adapter offers precise control and requires ongoing compatibility maintenance.
- Local inference keeps model calls local but requires suitable hardware and quality evaluation.
- A deployed gateway can centralize model policy across consumers, with an additional service and data boundary.

## Consequences

A shared interface reduces coupling to any one SDK. LiteLLM adds dependency and supply-chain exposure. Providers differ in supported parameters, response behavior, cost, telemetry, retention, and score results. Switching providers requires validation.

## Current implementation

The score module calls LiteLLM directly and also owns prompts, retries, and validation. There is no separate gateway service. SEC-F03, SEC-F04, and SEC-F05 track data minimization, reusable error handling, and untrusted input handling.

## Reconsideration conditions

Revisit if dependency risk, provider incompatibility, quality or cost results, or a second consumer makes the existing boundary inadequate.

## References

- [Current scoring](../ARCHITECTURE.md#12-scoring)
- [Security and privacy](../SECURITY_AND_PRIVACY.md)
- [v0.4 ranking](../ROADMAP.md#7-v04--intelligent-ranking)
- [Backlog](../../BACKLOG.md)
