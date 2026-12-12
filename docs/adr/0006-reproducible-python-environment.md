# ADR-0006 Use CPython, uv and locked dependencies

- Status: Accepted
- Original decision date: Unknown. The adoption was merged in PR #5.
- Recorded on: 2026-12-12

## Context

Minimum-version pip requirements let transitive versions drift between local and hosted test runs. Runtime and test tooling also need different installation scopes.

## Decision

Use CPython 3.14 and uv. Declare dependencies in `pyproject.toml`, generate and commit `uv.lock`, and separate runtime from development dependencies. Select controlled Python and uv versions for development and CI. A compatible CPython interpreter meeting the selected runtime requirements can come from any distributor.

## Alternatives

Retrospective analysis:
- Unpinned pip requirements had little maintenance overhead but allowed drift.
- Fully pinned pip can control versions and hashes with manual upkeep.
- pip-tools can compile pinned requirements, with separate input and output files to manage.
- Poetry provides project metadata and locking, with a different migration and workflow for this repository.
- uv provides a single project declaration and lock with grouped installs and a consistent command set.

## Consequences

Locked installation makes environments easier to reproduce and version changes easier to review. A lockfile records package sources and artifacts and still needs deliberate upgrades and advisory review. Developers and CI need the selected tool and interpreter.

## Current implementation

The verified development and CI baseline uses Python 3.14.11 and uv 0.13.10. Runtime-only sync excludes development tools. These pins are current implementation details. Compatible patch upgrades follow the normal dependency workflow without a new ADR. Python 3.15 remains a future evaluation.

## Reconsideration conditions

Revisit when a supported Python line ends, critical dependencies can no longer resolve or install reproducibly, or deployment and audit requirements make the tool unsuitable.

## References

- [ENG-006 pull request](https://github.com/tynski/job_search_agent/pull/5)
- [Project metadata](../../pyproject.toml)
- [Python baseline](../../.python-version)
- [Dependency workflow](../../CONTRIBUTING.md#maintain-dependencies)
- [Backlog](../../BACKLOG.md)
