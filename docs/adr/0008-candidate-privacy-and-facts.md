# ADR-0008 Protect candidate privacy and use verified candidate facts

- Status: Accepted
- Original decision date: Unknown
- Recorded on: 2026-12-12

## Context

Candidate information is needed for scoring and may identify the user. Source listings and model results can contain untrusted content. Factual claims affect professional decisions.

## Decision

Keep candidate material and credentials local where practical and minimize disclosure to providers. Use approved resume and reviewed profile information for candidate facts and distinguish those facts from preferences and inferences. Treat listings and responses as untrusted. Keep private candidate data, credentials, and production databases out of Git.

## Alternatives

Retrospective analysis:
- Unrestricted candidate payloads provide maximum context and increase disclosure.
- Redaction-based cloud scoring reduces disclosure of supported contact patterns while retaining identifiable career context.
- A minimized structured representation reduces disclosure further and needs evidence that scoring still works.
- Local-only evaluation keeps candidate inputs on the device and requires suitable quality and runtime performance.

## Consequences

Privacy limits may reduce scoring context. Redacted career histories can still identify people. Retention and telemetry depend on the actual service and account configuration.

## Current implementation

The scorer transmits redacted resume and profile text and candidate rubric data. Redaction does not anonymize the candidate. Candidate-shaped defaults remain in the extractor and scorer. ENG-005 improved retry and diagnostic handling. SEC-F01 through SEC-F06 remain tracked separately.

## Reconsideration conditions

Revisit disclosure and verification arrangements before switching to a provider with materially different terms, expanding the payload, hosting the application, or introducing a new candidate data source.

## References

- [Vision principles](../VISION.md#5-product-principles)
- [Security and privacy](../SECURITY_AND_PRIVACY.md)
- [Current scoring](../ARCHITECTURE.md#12-scoring)
- [ENG-005 audit](https://github.com/tynski/job_search_agent/pull/4)
- [Backlog](../../BACKLOG.md)
