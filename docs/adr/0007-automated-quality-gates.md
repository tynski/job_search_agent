# ADR-0007 Adopt automated quality gates and PR-based development

- Status: Accepted
- Original decision date: Unknown. The gates were introduced over several engineering tasks.
- Recorded on: 2026-12-12

## Context

A single maintainer reviews both human and AI-assisted changes. Tests and check results give the maintainer repeatable evidence for review, especially when generated changes are larger than their apparent scope.

## Decision

Use a feature branch and PR for approved work. Verify locked dependency installation, Ruff lint and formatting, pytest regressions and coverage in GitHub Actions. Require the CI check and explicit maintainer approval before merging.

## Alternatives

Retrospective analysis:
- Direct commits to master minimize ceremony and remove the pre-merge review and check opportunity.
- Manual validation is flexible but depends on consistent execution and environment setup.
- GitFlow and mandatory multi-person approval add coordination that a single-maintainer project cannot reliably sustain.

## Consequences

Reviewers can inspect a focused diff and repeat local checks. CI takes time to run and requires workflow maintenance. Coverage identifies exercised paths and can guide review. Correctness still depends on assertions, scenario selection, and judgment.

## Current implementation

ENG-001 established the baseline. ENG-002 and ENG-003 introduced hosted tests and Ruff. ENG-004 defined the branch and approval workflow, with the required `test` check verified on master. Detailed administrative settings are only partially evidenced. ENG-006 added locked installation.

## Reconsideration conditions

Revisit if measured flaky checks, runtime or review bottlenecks undermine the gate, or additional maintainers require a different approval structure.

## References

- [ENG-001 baseline commit](https://github.com/tynski/job_search_agent/commit/7ddbe89)
- [ENG-002 CI](https://github.com/tynski/job_search_agent/pull/1)
- [ENG-003 Ruff](https://github.com/tynski/job_search_agent/pull/2)
- [ENG-004 Git workflow](https://github.com/tynski/job_search_agent/pull/3)
- [ENG-006 locked CI](https://github.com/tynski/job_search_agent/pull/5)
- [Current workflow](../../.github/workflows/ci.yml)
