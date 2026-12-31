# Contributing

Thank you for helping improve `isitright`.

## Development setup

Python 3.11 or newer and `uv` are required.

```console
uv sync --locked --extra dev --extra all
uv run ruff check .
uv run mypy src
uv run python tools/export_schemas.py --check
uv run pytest
uv build
```

Tests must run offline after dependencies are installed and must not require API
keys. The sequential tests of the agents, data and research packs have a small seeded run in
the default suite and a full-size run behind a marker: `uv run pytest -m statistical
tests/test_run_loop_packs.py` (several minutes). The suite takes over an hour in one process. `uv run pytest -n 4 --dist loadgroup` runs it in
parallel (`pytest-xdist`, in the `dev` extra): `tests/conftest.py` keeps each test file on one
worker, and the files that can start a PostgreSQL server on one worker together. A test that fails
only in a parallel run is a defect to report, not a reason to skip it: run it alone first. CI runs
the serial command. A test that starts the bundled PostgreSQL server, directly or in a child
process, carries `@pytest.mark.bundled_postgres`: PostgreSQL refuses to run as root, so those tests
are skipped when the suite runs as root (in a container, say), and an unmarked one fails there. Add a regression test for every bug fix. Changes to report models require
running `uv run python tools/export_schemas.py` and committing the updated files in
`schemas/`.

## Pull requests

- Keep changes focused.
- Preserve the separation between observed disagreement, state validity, and defect
  attribution.
- Do not describe bounded agreement as equivalence.
- Document user-visible behavior and known limitations.
- Confirm Ruff, strict mypy, tests, schema freshness, and package builds locally.

Fixture semantics require owner review because they define expected behavior rather
than merely exercising implementation details. That covers entity schemas, constraints, hint
declarations, oracle rules and expected results: mark a draft with a `Proposed fixture: pending
owner review` header comment.

CI (`.github/workflows/ci.yml`) runs the checks above on Ubuntu and Windows with Python 3.11, 3.12
and 3.13, and on macOS (Apple Silicon) with the versions listed in its matrix. A macOS job that is
cancelled before any step runs, with "The job was not acquired by Runner of type hosted", ran out of
GitHub's runner capacity; it is not a test failure. Rerun the failed job.

A second CI job, `dependency-audit`, writes every registry dependency in `uv.lock` with its hashes
and without environment markers (`tools/lock_requirements.py`, so a Windows-only package is audited
on Linux too) and checks them with `pip-audit` against known vulnerabilities. A finding fails the
job; an exception goes into `ci.yml` with the advisory id and the reason. A locked dependency that
is not from a registry (a git, path or URL source) cannot be audited and fails the job too, unless
`ci.yml` names it with `--allow-unaudited NAME` and the reason; only the project itself is left out
without one. Every action in `.github/workflows` is pinned to a
commit, with the version tag in a comment (a test checks this): to update one, read the tag's commit
(`gh api repos/OWNER/ACTION/git/ref/tags/vX.Y.Z`, dereferencing an annotated tag) and change both.

## Releasing

The version is written in one place, `src/isitright/__about__.py`. The package metadata, `isitright
--version` and the tests read it from there. The changelog has one heading per release, newest
first: `## X.Y.Z - Title`. Add new entries under `## Unreleased` at the top. `tools/release.py`
changes the version and the top heading, nothing else:

```console
python tools/release.py X.Y.Z --dry-run                    # print the lines it would change
python tools/release.py X.Y.Z                              # release
python tools/release.py X.Y.Z.dev0 --title "Next thing"    # start a development version
```

A release turns `## Unreleased` into `## X.Y.Z - Title` and adds an empty `## Unreleased` above it.
The version you release needs no development version first: any version greater than the current
one works. A development heading `## X.Y.Z.devN - Title` is renamed the same way and keeps its
title. The title is `--title` (the workflow's `title` input), else the development heading's, else
the date.

It refuses (exit code 2, nothing written) a version that is not `X.Y.Z` or `X.Y.Z.devN`, one that
is not greater than the current version, one that already has a tag (`vX.Y.Z` or `X.Y.Z`), a
working tree with uncommitted changes to tracked files, a release that is not greater than the
version in the top changelog heading, and a new development version without `--title`.

Nothing is published, tagged or released without the repository owner's explicit approval.
Merging a release pull request is the approval to upload to TestPyPI. Approving the `pypi`
environment is the approval for PyPI, the tag and the GitHub release.

A release, step by step:

1. **You:** check every finding that the docs, the examples and the changelog present: open its
   trace and final state and confirm that the cause is the one the text states. Fix or withdraw any
   that isn't.
2. **You:** run the workflow **Prepare release** (Actions tab, `workflow_dispatch`, from
   `develop`) with the version. With `dry_run` checked (the default) it only prints the lines it
   would change. Without it, it cuts `release/X.Y.Z` from `develop`, runs `tools/release.py X.Y.Z`,
   commits, pushes and opens the pull request into `main`.
3. **You:** open that pull request, select **Approve workflows to run**, and merge it with a merge
   commit when CI is green. The documentation deploys from this merge.
4. **Automatic, then you:** the merge starts **Publish distributions**. Its build job runs the
   checks and builds the files; only when it passes are they uploaded to TestPyPI and installed
   from there. Then approve the `pypi` environment: it publishes to PyPI and creates the GitHub
   release and tag `vX.Y.Z`. A push to `main` publishes only a version `X.Y.Z` that has no tag, so
   development versions and later pushes publish nothing. To retry a failed run, or to publish a
   development version, run the workflow by hand on `main`.
5. **You:** check the published release. In a clean environment, `pip install isitright==X.Y.Z`
   from PyPI, run `isitright --version`, and run `isitright sql check`, `sql suite` and
   `sql replay` on the inputs of the [SQL quick start](docs/get-started/sql.md). The workflow
   installs from TestPyPI only, and checks only the version there.
6. **Automatic, then you:** the push to `main` starts **Sync main into develop**, which opens the
   pull request that merges `main` back into `develop` from a branch `sync/main-<commit>-into-develop`
   and turns on auto-merge. Open that pull request and select **Approve workflows to run**: CI on a
   pull request opened with the built-in `GITHUB_TOKEN` waits for this approval. It merges itself
   when CI is green. If the branches conflict (only when `develop` changed the same lines, for
   example the version), the pull request is left for you: merge `develop` into the sync branch,
   resolve, push, and merge it with a merge commit (not a squash or rebase, which would leave the
   commit on `main` out of `develop`). A rerun of the workflow keeps an open pull request and turns
   on auto-merge if it is off.
7. **Optional:** to make builds from `develop` report a version of their own instead of the last
   released one (reports record it), start a development version on a branch from `develop` with
   `python tools/release.py X.Y.Z.dev0 --title "..."`.

What the workflows need, once (none of it is set up by the repository itself). No token secret is
needed.

- **For Prepare release (step 2): one repository setting.** *Allow GitHub Actions to create and
  approve pull requests* (Settings, Actions, General, Workflow permissions). When it is off, the
  branch is pushed, the run fails and its message links to the page that opens the pull request.
- **For Sync main into develop (step 6): two repository settings.** *Allow GitHub Actions to create
  and approve pull requests* (Settings, Actions, General, Workflow permissions), so that the
  workflow can open the pull request, and *Allow auto-merge* (Settings, General, Pull Requests).
  When one is off, the run succeeds and its summary gives the next manual step, with a link.

What **Publish distributions** needs, once:

- **Trusted Publishers on TestPyPI and on PyPI**: owner `nicpo`, repository `isitright`,
  workflow `publish.yml`, environment `testpypi` on TestPyPI and `pypi` on PyPI. No API token is
  stored in GitHub; the publishing jobs request short-lived credentials. An index where the project
  does not exist yet takes a pending publisher.
- **The GitHub environments `testpypi` and `pypi`** (Settings, Environments), with required
  reviewers on `pypi`. Without a required reviewer the workflow does not stop before PyPI.

What holds for every release. **Publish distributions** enforces these:

- It runs only from `main`.
- On a fresh runner it installs the locked dependencies (`uv sync --locked`), runs ruff, mypy, the
  report schema check and the tests (Ubuntu, Python 3.11), builds, and runs `twine check` before any
  upload.
- It builds once. The same files go to TestPyPI and then to PyPI and are never rebuilt.
- It installs the version from TestPyPI and checks `isitright --version` before it publishes to
  PyPI.

These are yours to check before you merge the release pull request:

- CI has passed on the pull request. Publishing starts with the merge and does not wait for CI on
  `main`; the workflow's own tests cover one platform and one Python version.
- The version is new on both PyPI and TestPyPI. `tools/release.py` refuses a version that has a tag,
  not one that has files on an index, and the TestPyPI upload skips a file that is already there, so
  the smoke test would install the older upload.
- A version is never reused. PyPI files cannot be replaced, even after a release is deleted.

`pyproject.toml` requires `hatchling<1.32`, so distributions use Core Metadata 2.4, which the
current Twine can validate. Remove the cap once the publishing toolchain supports the newer
metadata.

## Documentation

[The documentation site](https://docs.isitright.ai) uses [Zensical](https://zensical.org). Pushing to `main` deploys `docs/` and `zensical.toml` to GitHub Pages through `.github/workflows/docs.yml`.

Write each Markdown paragraph on one source line. Separate paragraphs with a blank line. Link to other Markdown files using relative paths.

Describe current behavior. Put release history and feature announcements in [CHANGELOG.md](CHANGELOG.md). Keep the current package version out of documentation pages. Define it only in `src/isitright/__about__.py`.

Before submitting a documentation change, check that readers can find the page and reproduce the result.

1. Add new pages to the navigation in `zensical.toml` and update `docs/llms.txt` as needed.
2. Run changed commands and examples against the release being documented. Compare the output and generated files with the page.
3. With the development dependencies installed, check links and navigation, build a clean site and preview the affected pages locally.

    ```console
    python -m pip install zensical==0.0.74
    uv run pytest --no-cov tests/test_docs.py
    zensical build --clean
    zensical serve
    ```

## Layout

`src/isitright/core/` knows nothing about SQL or MCP and must not name a pack's fields or values
(a test enforces this for the families). A pack lives in `src/isitright/packs/<name>/`. The core's
extension API is public and experimental until a pack is written by someone else.
