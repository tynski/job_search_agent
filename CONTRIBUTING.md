# Development workflow

`master` is the stable default branch. Work on one approved item from `BACKLOG.md` per branch. Start with a clean working tree and synchronize `master` before branching.

```bash
git status
git switch master
git pull --ff-only origin master
git switch -c feature/ENG-XXX-description
```

Present the implementation plan and get maintainer approval before editing files. Use the backlog ID when available and a short description in the branch name.

| Work | Branch pattern |
| --- | --- |
| Engineering feature | `feature/ENG-XXX-description` |
| Data feature | `feature/DATA-XXX-description` |
| Collector feature | `feature/COL-XXX-description` |
| Bug fix | `fix/XXX-description` |
| Refactor | `refactor/XXX-description` |
| Documentation | `docs/XXX-description` |
| Maintenance | `chore/XXX-description` |

## Validate and commit

Use the uv version documented in the README from the repository root.

```bash
uv lock --check
uv sync --locked
uv pip check
uv run --locked ruff check .
uv run --locked ruff format --check .
LITELLM_LOCAL_MODEL_COST_MAP=True uv run --locked python -m coverage run --branch --source=agent,src -m pytest
uv run --locked python -m coverage report -m
git status
git diff
```

If you set `UV_PROJECT_ENVIRONMENT` to preserve an existing virtual environment, run `uv pip check --python "$UV_PROJECT_ENVIRONMENT/bin/python"` to check the selected environment.

Stage only reviewed files and inspect the staged diff. Keep each commit coherent. Separate formatting, mechanical refactoring, and functional changes where practical. Begin the subject with the task ID when available, for example `ENG-004 Document Git development workflow` or `COL-001 Extract Greenhouse collector adapter`.

```bash
git add path/to/reviewed-file
git diff --staged
git commit -m "ENG-XXX Description"
```

## Maintain dependencies

`pyproject.toml` declares runtime dependencies and the development group. uv generates `uv.lock` with resolved versions and artifact hashes. The application runs from this repository without a build backend. Keep the declarations and lock in the same commit, and generate lock changes through uv.

| Task | Command |
| --- | --- |
| Install development environment | `uv sync --locked` |
| Install runtime dependencies only | `uv sync --locked --no-dev` |
| Verify the lock matches declarations | `uv lock --check` |
| Inspect the dependency tree | `uv tree --locked` |
| Add an approved runtime dependency | `uv add <package>` |
| Add an approved development dependency | `uv add --dev <package>` |
| Upgrade one dependency | `uv lock --upgrade-package <package>`, then `uv sync --locked` |
| Upgrade all dependencies | `uv lock --upgrade`, then `uv sync --locked` |

Use the normal feature branch and PR workflow for dependency changes. Review direct and transitive lock changes and run all checks. Plan broad upgrades explicitly. To change the Python patch, update `.python-version`, install the matching interpreter, and validate both environments and CI on the new patch. Refresh the lock with `uv lock` if the version range or declarations change.

If locked sync reports a stale lock, check for changes to `pyproject.toml` and `uv.lock`. Restore the matching files from Git or regenerate the lock on the approved dependency branch. If interpreter selection fails, check `uv --version` and use `uv sync --locked --python /path/to/python3.14` with the exact patch from `.python-version`. An approved audit tool that expects pip requirements can consume an on-demand export from `uv export --locked --no-dev --format requirements-txt`.

## Changelog and releases

Record user-relevant changes under Unreleased in the [changelog](CHANGELOG.md). Routine task branches keep the current project version. Use the [release guide](docs/RELEASING.md) for separately approved release work, including the dedicated `release/vMAJOR.MINOR.PATCH` preparation branch.

## Maintain documentation

Update affected documentation in the same PR as an implementation change. Verify examples against code and tests, label proposals, keep the backlog and changelog in sync, and keep private information out of all examples. Link to the authoritative document for detail. Record significant architecture decisions through the ADR process and obtain maintainer approval for strategic changes.

| Responsibility | Authoritative source |
| --- | --- |
| Installation, usage, and configuration | [README](README.md) |
| AI-assisted development instructions | [AGENTS](AGENTS.md) |
| Approved implementation scope and task status | [Backlog](BACKLOG.md) |
| Development and validation workflow | [CONTRIBUTING](CONTRIBUTING.md) |
| User-relevant changes and release history | [Changelog](CHANGELOG.md) |
| Product purpose and boundaries | [Vision](docs/VISION.md) |
| Milestones and acceptance criteria | [Roadmap](docs/ROADMAP.md) |
| Current implementation | [Architecture](docs/ARCHITECTURE.md), checked against code and tests |
| Security policies and operating precautions | [Security and privacy](docs/SECURITY_AND_PRIVACY.md) |
| Versioning, release, upgrade, and rollback | [Release guide](docs/RELEASING.md) |
| Decisions, statuses, and rationale | [ADR index](docs/adr/README.md) |
| Application version and dependency declarations | [pyproject.toml](pyproject.toml) |
| Development Python baseline | [.python-version](.python-version) |
| Resolved dependencies | [uv.lock](uv.lock) |

## Publish and review

Use an authenticated GitHub CLI or GitHub's web interface. For the CLI, copy the template and fill out the copy before creating the PR. Use `N/A` with a brief explanation where a section or checklist item does not apply.

```bash
git push -u origin HEAD
pr_body=$(mktemp)
cp .github/pull_request_template.md "$pr_body"
${EDITOR:-vi} "$pr_body"
gh pr create --base master --title "ENG-XXX Description" --body-file "$pr_body"
rm "$pr_body"
gh pr checks --watch
gh pr diff
gh pr view
```

Review the diff, resolve review conversations, and confirm the GitHub Actions `test` check passed for the current PR head. Obtain explicit maintainer approval before merging. For a solo maintainer, record the approval in the review discussion or task conversation.

```bash
gh pr merge --squash --delete-branch --subject "ENG-XXX Description"
git switch master
git pull --ff-only origin master
```

## Recover safely

- **Failed CI.** Read the failed step, reproduce it locally, and push a fix on the same feature branch. Rerun a job if its failure was transient. Recheck CI on the latest head before requesting merge approval.
- **Merge conflict.** Start with a clean feature branch, run `git fetch origin`, then merge `origin/master` into the feature branch. Resolve and review conflicts, rerun checks, and push. Use `git merge --abort` to abandon the in-progress merge. Never force-push `master`.
- **Abandoned branch.** Close the PR with the reason and preserve any commits or uncommitted changes you need. Remove the remote or local branch only after confirming the work can be discarded. A refusal from `git branch -d` means Git did not find the branch history merged into its comparison branch. Verify the work before any forced deletion, including after a squash merge.
- **Broken master.** Open a revert or repair PR and use the normal review and CI path. If a stale required check blocks the repair, the maintainer can explicitly authorize a temporary settings change, record it, and restore and verify the requirement as soon as the repair passes.

## GitHub settings

The maintainer must explicitly approve settings changes. Under **Settings → General → Pull Requests**, enable squash merging with the PR title as the default squash message, disable merge commits and rebase merging, enable automatic deletion of merged head branches, and keep auto-merge disabled.

Under **Settings → Branches**, configure a classic rule targeting `master`. Require a PR with zero required approving reviews, require the GitHub Actions `test` check, require conversation resolution and linear history, and enable **Do not allow bypassing the above settings**. Keep the up-to-date branch requirement, force pushes, and branch deletion disabled. Verify the saved rule and check source in GitHub before treating protection as active.
