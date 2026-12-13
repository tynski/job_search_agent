# Releasing the job search agent

The maintainer approves release scope, merge, tagging, and publication. CI automates validation. Release preparation, annotated tags, and GitHub Releases are manual. Revisit automation if release frequency or recurring preparation errors justify the maintenance cost.

## Versioning and changelog

Use [Semantic Versioning](https://semver.org/) with `MAJOR.MINOR.PATCH`. After 1.0, increment MAJOR for incompatible changes, MINOR for compatible features, and PATCH for compatible fixes. Before 1.0, a minor release may include explicitly documented breaking changes. Plan minor releases around the approved [roadmap](ROADMAP.md) and group related work. Routine backlog changes do not need a version bump.

For each release, describe compatibility changes to CLI arguments and commands, configuration keys or formats, database schemas and migrations, candidate profile formats, supported Python versions, and external integration requirements. Explain any action users need to take.

- A **roadmap milestone** is a planning target with acceptance criteria.
- The **application version** is declared in [`pyproject.toml`](../pyproject.toml). The root project entry in `uv.lock` is generated from it.
- The **Git tag** is an annotated reference to a verified release commit, named `vMAJOR.MINOR.PATCH`.
- A **GitHub Release** publishes reviewed notes and source archives for an existing tag.

Optional prereleases use Python-compatible metadata such as `0.2.0rc1`, a matching Semantic Versioning tag such as `v0.2.0-rc.1`, and the GitHub prerelease flag. State prerelease limits in the notes and require the same approval steps.

Keep user-relevant changes in [Unreleased](../CHANGELOG.md#unreleased). Summarize them under Added, Changed, Fixed, Security, or another applicable category. Move the approved scope to a dated version section during release preparation and keep out-of-scope work under Unreleased. Use verified publication history when documenting earlier releases. A milestone or a metadata version alone supplies no publication date.

## Release readiness

Review the applicable roadmap exit criteria, [backlog](../BACKLOG.md), [accepted ADRs](adr/README.md), and [current architecture](ARCHITECTURE.md). Confirm that required tasks are complete, CI is green, and recovery guidance is available. Record the intended scope and get maintainer approval to prepare it.

Review [security and privacy](SECURITY_AND_PRIVACY.md), including open follow-ups. Consider each relevant item's severity, exposure, and containment. A known critical security or data integrity issue must be contained before release. Document remaining risks and obtain explicit acceptance where appropriate. Audit completion records what was reviewed and leaves remediation status separate.

## Prepare a release PR

1. Check that the working tree is clean, switch to `master`, and fast-forward from `origin/master`. For an approved release, create a dedicated branch such as `release/v0.2.0`. Use the usual PR and merge workflow for the branch.
2. With the [pinned uv release](../pyproject.toml) and the interpreter from [`.python-version`](../.python-version), set the approved project version. The commands below illustrate a future release.

   ```bash
   uv version 0.2.0 --no-sync
   uv lock --check
   git diff -- pyproject.toml uv.lock
   ```

   `uv version … --no-sync` updates project metadata and regenerates the lock without syncing the environment. Review the diff for unexpected direct or transitive changes. A version-only rehearsal with uv 0.13.10 changed only the project version and the lock's root project version. If package versions, sources, or hashes change, investigate and obtain approval before proceeding. Generate any lock updates through uv.
3. Move the approved changelog entries into a version section with the approved date in `YYYY-MM-DD` format. Update applicable backlog, roadmap, and compatibility documentation. If scope or date changes, update the preparation PR and revalidate the revised candidate. If the PR already merged, use a follow-up PR before tagging and verify the resulting revision.
4. Record the candidate commit SHA and run the [validation checks](#validate-the-release-candidate). Open the PR, verify hosted checks, and obtain explicit maintainer approval for merge.
5. After merge, identify the exact release commit on `master` and verify its hosted `test` check. The PR check covers the PR candidate. The merged commit needs its own successful run.

## Validate the release candidate

Use a clean checkout and a fresh development environment with the pinned Python and uv. Record the exact revision with `git rev-parse HEAD`.

```bash
uv lock --check
uv sync --locked
uv pip check
uv run --locked ruff check .
uv run --locked ruff format --check .
LITELLM_LOCAL_MODEL_COST_MAP=True uv run --locked python -m coverage run --branch --source=agent,src -m pytest
uv run --locked python -m coverage report -m
```

Compare results and coverage with the latest verified baseline and explain changes. Check installation, configuration, commands, and links against the candidate revision. Recheck security and privacy gates and the tracked contents that will go into source archives.

When validating the runtime-only path, use a separate clean environment with `uv sync --locked --no-dev`. Use `uv pip check` against that environment and an offline smoke check such as `uv run --locked --no-dev python -m agent.track --help`. When schema or data changes are included, validate migration, tracking preservation, backup, restore, and rollback behavior with synthetic fixtures before operating on real data.

## Verify and tag the release commit

After explicit tagging authorization, set `release_tag`, `release_commit`, and `release_title` to the approved values. For example, the intended format is `v0.2.0` and `v0.2.0 — Engineering Foundation`. Derive the SHA from the merged preparation PR, then confirm the successful `master` push run is for that exact SHA.

```bash
git switch master
git pull --ff-only origin master
git merge-base --is-ancestor "$release_commit" origin/master
gh run list --workflow ci.yml --branch master --event push --commit "$release_commit"
git tag --list "$release_tag"
git ls-remote --tags origin "refs/tags/$release_tag" "refs/tags/${release_tag}^{}"
```

Stop if the SHA is wrong, CI is missing or failed, a tag exists, or the remote lookup fails. Check the version and changelog at that SHA. After these checks, create and push the one approved annotated tag.

```bash
git tag -a "$release_tag" "$release_commit" -m "$release_title" &&
  test "$(git cat-file -t "refs/tags/$release_tag")" = tag &&
  test "$(git rev-parse "refs/tags/${release_tag}^{commit}")" = "$release_commit" &&
  git push origin "refs/tags/$release_tag"
git ls-remote --tags origin "refs/tags/$release_tag" "refs/tags/${release_tag}^{}"
```

Verify that the peeled remote reference matches the release SHA. Stop and investigate discrepancies. Treat published tags as immutable in normal operation. Resolve a defective release through a corrective release and new tag. Creating, moving, or deleting a published release tag requires explicit authorization.

## Publish and verify the GitHub Release

With explicit publication approval, use the verified tag and reviewed notes. Prepare notes from the changelog, including the objective, improvements, fixes, compatibility, installation and upgrade steps, known limitations, documentation links, and migration or recovery instructions where applicable. Set `release_notes` to the reviewed local notes file.

```bash
gh release create "$release_tag" --verify-tag --title "$release_title" --notes-file "$release_notes"
gh release view "$release_tag"
```

Add `--prerelease` for an approved prerelease. Verify the published title, tag, notes, and source archive links, and confirm the archive corresponds to the verified commit. GitHub's generated source archives support the current uv-from-source workflow. Packaging, binary distribution, container images, publishing to PyPI, and automated deployment remain outside this release process. See the [GitHub CLI command reference](https://cli.github.com/manual/gh_release_create).

## Upgrade and rollback

1. Read the target release notes and verify the tag and commit. Protect local changes by using a separate checkout or a detached worktree, for example `git worktree add --detach ../job-search-agent-release "$release_tag"` after fetching and verifying the tag. Follow the target revision's [installation instructions](../README.md#installation) for the corresponding Python and uv versions. Install its locked dependencies before switching over.
2. Preserve private configuration, credentials, candidate files, and SQLite data. Runtime paths commonly resolve relative to the working directory. Check which files and database the new checkout will use. Validate against synthetic data before pointing it at private state. Keep the known working revision and environment available.
3. If an upgrade fails, return to the verified working application revision and its locked environment. Check database and configuration compatibility before reusing data touched by the newer version. Application rollback changes code and dependencies. Database rollback requires a proven recovery procedure, since an older tag does not reverse schema or data changes.

For releases that include schema or data changes, require a tested pre-migration backup and restore plan. Verify restoration on synthetic fixtures, including WAL or legacy cases where applicable. State the compatible schemas and whether rollback is supported, and confirm tracking survives. Stop writers before recovery and obtain explicit approval before destructive repair or restore. If compatibility is uncertain, keep the old and new application environments separate and avoid reopening the changed database with older code until recovery is agreed.

Current main-file copies do not provide a verified concurrent-write or WAL-safe restore guarantee. DATA-002 and DATA-004 track migration, recovery, and lifecycle safeguards. See the [persistence architecture](ARCHITECTURE.md#9-persistence) and [backlog](../BACKLOG.md).

## Reusable release checklist

### Required

- [ ] Roadmap exit criteria, required backlog tasks, and architecture and ADR consistency are verified.
- [ ] Project version and generated lock match. Changes to package versions and integrity metadata are reviewed.
- [ ] Changelog scope and date, documentation, and compatibility notes are accurate.
- [ ] Clean locked development install and dependency consistency checks pass.
- [ ] Ruff linting and formatting pass.
- [ ] Regression tests and coverage comparison pass.
- [ ] Security and privacy review is documented, with critical issues contained.
- [ ] Required PR checks and the hosted check on the exact `master` release commit pass. Record both SHAs.
- [ ] The annotated tag resolves locally and remotely to the verified SHA.
- [ ] GitHub Release notes and source archives are verified after publication.

### Conditional

- [ ] Runtime-only install and offline smoke check pass when applicable.
- [ ] For schema or data changes, verify migration, backup, restore, tracking preservation, and documented rollback support.
- [ ] For prereleases, verify normalized version, tag, prerelease flag, and known limitations.

### Maintainer approvals

- [ ] Approve release scope and accept remaining risks.
- [ ] Approve merging the validated release preparation PR.
- [ ] Authorize tagging the exact verified commit.
- [ ] Approve the release notes and GitHub Release publication.
