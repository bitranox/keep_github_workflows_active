# Changelog

## [Unreleased]

## [3.0.1] - 2026-12-02

### Fixed

- `keep-github-workflows-active --traceback` and `keep-github-workflows-active --no-traceback`
  without a subcommand print the help and exit `0`, like a bare call. They used to run an empty
  placeholder that printed nothing. The unused `cli.cli_main` helper is removed;
  `noop_main` stays in the package root.

## [3.0.0] - 2026-11-27

### Changed

- Runtime dependency floors raised: `lib_cli_exit_tools >=2.4.1 -> >=2.5.0`,
  `pydantic >=2.14.1 -> >=2.14.4`.
- Supported platform is now Python 3.15 on Linux only: `requires-python = ">=3.15"`, the
  classifiers name 3.15 and `Operating System :: POSIX :: Linux`, and CI runs `ubuntu-latest`
  on 3.15 only (the "Activate Workflows" jobs no longer float on `3.x` or pin 3.13). The
  scheduled run failed because `requires-python` still admitted 3.10 while the classifiers began
  at 3.14: bmk raised the `import-linter` floor to 2.17, and `uv lock` could not resolve it for
  3.10, where 2.16 and later do not install.
- `enable-all-workflows` and `delete-old-workflow-runs` reuse one HTTPS connection per run through
  a `requests.Session` (`github_session()`), instead of opening a new one for every API call
  (measured against api.github.com: 128 ms per call before, 45 ms after). The listing, enable and
  delete functions now take that `session` in place of `github_token`; the two entry points keep
  their `owner` / `github_token` parameters.
- The skipped workflow types are one read-only table, `SKIPPED_WORKFLOWS`, holding each
  `SkippedWorkflowType`'s file name prefix and skip reason; it replaces the
  `SKIPPED_WORKFLOW_PREFIXES` dict and the per-type `if`/`elif` of reasons, under which a type
  added without its reason branch had its workflows enabled anyway. A type without a row now fails
  the test suite. The skip messages are unchanged.

### Fixed

- A GitHub reply missing a field the tool acts on now stops the run with
  `Unexpected GitHub reply for <what>: <field path>: <reason>` (or "the body is not JSON"). The
  reply models used to default those fields, so a run without `id` was read as run `0` (and
  `delete-old-workflow-runs` would have sent `DELETE .../actions/runs/0`), a repository without
  `name` as `''`, and a reply that was not a listing at all as an empty one, reporting
  "Found 0" and exiting 0.
- `notebooks/Quickstart.ipynb` installs the checkout it runs in, so CI's "Execute notebooks" job
  tests the commit under test. It used to install `git+https://github.com/...` every time, which is
  the pushed default branch, so a pull request's notebook run tested the code already there.
  Outside a checkout (a downloaded notebook) it still installs from GitHub.

## [2.3.6] - 2026-10-15

### Fixed

- The source distribution ships only the package, its tests, its docs, `README.md`, `LICENSE`,
  `CHANGELOG.md` and `pyproject.toml` (an include list). Earlier sdists also carried every other
  root file and, in a local build, anything hidden only through `.git/info/exclude` or a nested
  `.gitignore`. `tests/test_packaging.py` builds the sdist and wheel and checks both; `hatchling`
  joins the dev extra for it.

### Changed

- Ruff selects `C90` (mccabe), so a function over cyclomatic complexity 10, the house hard limit,
  now fails `make test`; before, nothing enforced it.

### Tests

- The `os_windows`, `os_macos`, `os_linux` and `os_posix` markers now skip a test off its platform
  (`pytest_runtest_setup` in `tests/conftest.py`); registered in `pyproject.toml` alone they skipped
  nothing, so a test trusting its marker ran everywhere. `tests/test_platform_markers.py` pins it.

## [2.3.5] - 2026-10-12

### Added
- Python 3.15 is a supported version: declared in the classifiers, so CI and `make test-all` run it.
- `uv.lock` is committed, and `[tool.uv] exclude-newer` sets a cooldown that keeps releases younger
  than it out of the lock. CI installs exactly the locked tree on push and pull request; the nightly
  scheduled run still resolves afresh to catch upstream breakage early.

### Changed
- The install section explains why installing with uv protects against supply-chain attacks and why
  a plain `pip install` from PyPI does not.
- `rtoml` floor raised to 0.14.0, the first release with Python 3.15 wheels.

## [2.3.4] - 2026-10-05

### Fixed
- `python -m keep_github_workflows_active` now runs `cli.main()` like the console scripts; a usage error (bad flag, unknown command) exits 2 instead of 1.

### Changed
- Raised dependency and dev tool floors to their current releases.

## [2.3.3] - 2026-07-24

### Changed
- Added the curated bitranox `[tool.ruff.lint].select` (pycodestyle/pyflakes/isort/bugbear/pylint/bandit/etc.) plus a Pydantic `flake8-type-checking.runtime-evaluated-base-classes` entry; ruff 0.16's ~920-rule default (no explicit `select`) was about to reflood CI with unrelated rule families.
- Made internal traceback-preference helpers (`apply_traceback_preferences`, `_announce_traceback_choice`, `_traceback_limit`, `_restore_when_requested`) and the `cli` root command keyword-only for their boolean parameters (PLR0917/FBT001); updated every call site and doctest.
- Replaced `print()` calls in `__init__conf__.print_info` and `keep_github_workflow_active.py` (workflow activation/removal progress messages) with `sys.stdout.write`/`sys.stderr.write` (T201).
- Replaced the ASCII en-dash (`–`) with a plain hyphen across module docstrings (RUF002).
- Named the GitHub API "not found" status code as `HTTP_STATUS_NOT_FOUND` instead of the bare `404` (PLR2004).

### Fixed
- CI: `make test` was red under the latest `ruff` (0.16 default rule explosion on a no-`select` repo); the fixes above make it pass again.

## [2.3.2] - 2026-06-14

### Changed
- Added a `typed_click.py` facade wrapping rich-click's `option` / `version_option` decorators behind explicit, fully-known signatures, keeping the CLI strict-clean under pyright 1.1.410 (`reportUnknownMemberType`) without disabling the rule (ignore isolated to the facade).
- Bumped `lib_cli_exit_tools` floor to `>=2.3.2`.

## [2.3.1] - 2026-05-14

### Fixed
- Annotated `headers` dicts in `keep_github_workflow_active.py` as `dict[str, str | bytes]` so pyright accepts them as `requests` `HeadersType` (which is `MutableMapping[str, str | bytes]` and invariant on the value type). Restores green CI under types-requests 2.34.

### Security
- Refreshed pip-audit ignore list: removed resolved entries for gitpython (`CVE-2026-42215`, `CVE-2026-42284`, `CVE-2026-44244`) and python-multipart (`CVE-2026-42561`); kept the pip CVEs (`CVE-2026-3219`, `CVE-2026-6357`) since the CI runner still ships pip 26.0.1; added `CVE-2026-44405` (paramiko, no fix yet) and `CVE-2026-44431`/`CVE-2026-44432` (urllib3 2.6.3 in the local bmk toolchain, fixed in 2.7.0)

## [2.3.0] - 2026-05-03

### Added
- New `SkippedWorkflowType.UPDATE_GRAPH` enum value to skip GitHub-managed `update-graph` workflows during enablement (these can't be enabled via the standard Actions API)
- New pytest `integration` marker registered in `pyproject.toml`; live-API tests in `tests/test_github_integration.py` now carry both `local_only` and `integration` markers so `make testintegration` collects them

### Changed
- CI/CD workflow updated: `default_cicd_public.yml` matrix and codecov-action v6
- `updrootvol` automation cleanup: removed snyk badge from README

### Security
- Added `CVE-2026-3219` (pip 26.0.1 concatenated tar+ZIP confusion, no fix yet) to pip-audit ignore list
- Cleaned obsolete entries from pip-audit ignore list (resolved or not flagged): `GHSA-4xh5-x5gv-qwph`, `CVE-2026-4539`, `CVE-2026-25990`, `CVE-2025-8869`, `CVE-2026-1703`
- Restored `PYSEC-2022-42969` after verifying `py` 1.11.0 is still flagged in the local audit environment

## [2.2.0] - 2026-03-29

### Added
- Support for GitHub organisations in `get_repositories` (tries `/orgs/` endpoint first, falls back to `/users/`)
- New CI job to activate workflows and delete old runs for RotekHandelsGmbH organisation
- Dynamic workflow discovery in integration tests instead of hardcoded repo/workflow names

### Fixed
- Strip whitespace from config values at lookup time (fixes Python 3.14 `http.client` rejecting header values with trailing newlines)
- Integration tests now skip unconditionally in CI using `CI` env var detection
- Fixed masked credential detection to use substring check instead of equality

### Security
- Cleaned up CVE exclusion list: removed resolved entries (PYSEC-2022-43012, PYSEC-2025-49, CVE-2024-6345, CVE-2026-1703, CVE-2026-26007, CVE-2026-25990, CVE-2025-8869, CVE-2026-25645)

## [2.1.5] - 2026-03-25

### Changed
- Updated CI/CD workflows: improved artifact upload/download actions, updated runner configurations
- Updated Makefile with streamlined build targets

### Security
- Added CVE-2026-25990 (pillow), CVE-2025-8869 (pip), CVE-2026-25645 (requests) to pip-audit ignore list
- Added CVE-2026-4539 (pygments) to pip-audit ignore list

## [2.1.4] - 2026-02-13

### Fixed
- Fixed shellcheck SC1083 warning and shfmt formatting in `reset_git_history.sh`

### Changed
- Updated CI/CD workflows: added Bash 4+ support for macOS, streamlined metadata extraction action
- Updated README badge path

### Dependencies
- Bumped `lib_cli_exit_tools` to `>=2.3.0`
- Bumped `ruff` to `>=0.15.1`
- Bumped `import-linter` to `>=2.10`

### Security
- Added CVE-2026-1703 and CVE-2026-26007 (cryptography 46.0.3) to pip-audit ignore list

## [2.1.3] - 2026-02-01

### Fixed
- Fixed pyright errors in `test_metadata.py` by replacing `tomllib` (Python 3.11+) with `rtoml` for Python 3.10 compatibility

### Added
- Added `local_only` pytest marker for tests requiring GitHub credentials
- Created `test_github_integration.py` with dedicated GitHub API integration tests
- Tests marked `local_only` are excluded from public CI (`default_cicd_public.yml`) but run in `activate_workflows.yml` where secrets are available

### Changed
- Excluded `keep_github_workflow_active.py` from doctest collection (doctests access GitHub API when credentials available)
- Added setuptools vulnerability exceptions to pip-audit (PYSEC-2022-43012, PYSEC-2025-49, CVE-2024-6345) - transitive dependency pinned by build tools

## [2.1.2] - 2025-12-15

### Changed
- Migrated scripts to use `rtoml` for TOML parsing

### Dependencies
- Bumped `lib_cli_exit_tools` to `>=2.2.2`
- Bumped `ruff` to `>=0.14.9`
- Bumped `textual` to `>=6.9.0`
- Bumped `import-linter` to `>=2.9`
- Added `rtoml>=0.13.0` as dev dependency for improved TOML handling

## [2.1.1] - 2025-12-08

### Changed
- **Data Architecture Enforcement**: Refactored to follow strict Pydantic/Enum architecture rules.
  - `EnvConfig` now uses `__getattr__` for typed attribute access instead of dict-style `.get()` method
  - Added `PaginationLink` Pydantic model for typed pagination header handling
  - Replaced dict key access (`response.links.get("next")`) with typed model access (`link.url`)
  - Added `get_value()` method to `EnvConfig` for explicit key lookup

### Dependencies
- Added `pydantic>=2.10.0` as a runtime dependency for typed data models

### Documentation
- Updated `CLAUDE.md` with Data Architecture Rules section documenting:
  - Core principles (Pydantic at boundaries, no internal dicts, Enums for constants)
  - Key Pydantic models and Enums used in the project
  - Framework exceptions where dict usage is required
- Fixed incorrect path reference in Versioning section (`lib_cli_exit_tools` → `keep_github_workflows_active`)

## [2.1.0] - 2025-10-29
### Security
- **Added comprehensive credential sanitization** to prevent token leakage in logs.
  - New `sanitization` module with functions to redact sensitive data
  - All logging calls now sanitize messages before output
  - Protects GitHub tokens (ghp_*, gho_*, etc.), API keys, and authorization headers
  - Token pattern detection using regex for various formats (hex, base64, GitHub-specific)
  - Dictionary and nested structure sanitization for structured logging
  - 100% test coverage with 31 dedicated tests
  - Comprehensive security documentation in `docs/systemdesign/SECURITY.md`

## [2.0.0] - 2025-10-23
### Changed
- Removed pre-3.13 compatibility shims and migrated internal modules to native
  Python 3.13 type syntax (e.g., ``list[str]`` and ``Sequence[str] | None``).
- Hardened GitHub token discovery by falling back to project ``.env`` files
  when environment variables are unset.
- Surfaced workflow maintenance helpers as CLI commands
  (``enable-all-workflows`` and ``delete-old-workflow-runs``) with optional
  override parameters.
- Added explicit HTTP timeouts to GitHub workflow maintenance calls to avoid
  hanging requests.
- Simplified CI matrix to run only on ``ubuntu-latest`` with the rolling
  ``3.x`` CPython release.
- Updated CI packaging checks to execute the CLI from the pipx binary directory
  and via ``uv tool install --from dist/*.whl`` to confirm the built wheel
  exposes the console entry point correctly.
- Refined packaging verification to leverage the pipx binary directory and
  install the local wheel via ``uv tool install --from dist/*.whl``.
- Corrected the CI pipeline to use the current ``astral-sh/setup-uv@v6`` action
  tag.

### Dependencies
- Bumped ``ruff`` to ``>=0.14.1`` and ``textual`` to ``>=6.4.0``.
- Declared ``requests`` as a runtime dependency to support GitHub API calls when
  the package is installed.
