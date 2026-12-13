# Changelog

This log records changes relevant to users and maintainers. The historical functional MVP ran from source and provided collection, filtering, scoring, a terminal digest, and local tracking. As of the ENG-008 release review, no formal v0.1.0 tag or GitHub Release was found. The `0.1.0` project metadata identified the source baseline.

## [Unreleased]

### Added

- Added a mocked two-run pipeline regression test and reproducible line and branch coverage reporting. (ENG-001)
- Added GitHub Actions validation for pushes and pull requests targeting `master`. (ENG-002)
- Added Ruff linting and formatting checks locally and in CI. (ENG-003)
- Added a feature-branch, pull request, and maintainer approval workflow with a PR template and a required `test` check on `master`. (ENG-004)
- Documented the approved product vision and strategic roadmap, current CLI architecture, and architectural decisions. The ADR for source-qualified listing identity remains proposed. (ENG-007A–C)
- Added the changelog and manual release, upgrade, and rollback procedure. (ENG-008)

### Changed

- Replaced the pip requirements files with uv-managed, locked runtime and development environments. Development and CI use a pinned Python 3.14 patch. (ENG-006)

### Fixed

- Corrected the documentation for description deduplication and score reuse. A prompt version change alone leaves scored rows in place. (ENG-007B)
- Reconciled CLI, configuration, scoring, privacy, and project governance documentation with the implementation and approved decisions. (ENG-009)

### Security

- Expanded ignore rules for local private files and SQLite sidecars and documented privacy boundaries and exposure response. (ENG-005)
- Extended scoring redaction to candidate rubric text, stopped sending malformed model responses back in corrective retries, and sanitized newly recorded scoring diagnostics. Security follow-ups remain open. (ENG-005)
