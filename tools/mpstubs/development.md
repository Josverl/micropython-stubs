
## Requirements and behavior

- Package metadata and checker configuration templates are bundled with each
  release. Setup does not contact GitHub or fetch remote repository files.
  Update `mpstubs` to receive newer snapshots.
- Installing stub packages still requires access to PyPI unless they are
  already available in your installer's cache or configured package source.
- Stub installation uses the first available command in this order: `uv`,
  `pipx` (running pip), then `pip`. At least one must be available on `PATH`.
- Stubs are installed into the target directory, not into mpstubs' environment.
- This package replaces `setup_micropython_stubs.py`. The old standalone script
  and raw-GitHub-URL `uv run` command are retired; use `uvx mpstubs` instead.
- The package bundles the package-index JSON and setup template, not stub sets,
  metadata databases, or type checker executables.

## Development

From the repository root, without installing the root project's extras:

```bash
uv run --directory tools/mpstubs pytest
uv run --project tools/mpstubs ruff check --config tools/mpstubs/pyproject.toml tools/mpstubs/src tools/mpstubs/hatch_build.py tools/mpstubs/refresh_resources.py tools/mpstubs/tests
uv run --project tools/mpstubs pyright --project tools/mpstubs
uv run --project tools/mpstubs python tools/mpstubs/refresh_resources.py
uv build --project tools/mpstubs --out-dir tools/mpstubs/dist
uv run --project tools/mpstubs twine check tools/mpstubs/dist/*
```

Regression tests cover existing `pyproject.toml` projects, including preservation
of unrelated settings, checker updates with and without `--force`, and repeat runs.

The build includes `data/stub-packages.json` directly from the repository; do not
copy it into the package source. Source distributions include the JSON so wheels
can also be built outside the checkout. Editable development installs read the
repository file directly.

The bundled template comes from `examples/src/pyproject.toml`. Run
`refresh_resources.py` after changing that source and commit the updated template.
Tests check it remains synchronized.
The starter project files are maintained separately in `src/mpstubs/scaffold/`.
The `{{src_folder}}` placeholder is replaced with the selected source location
when each file is copied; script substitutions are quoted for their shell.
The user-facing template incorporates the Pyrefly/Zuban settings and current
Ty configuration from `tests/quality_tests/_configs/pyproject.toml`, adapted for
the selected source and stub directories, without test-only suppressions.

Set `MPSTUBS_DIST` to the absolute distribution directory to additionally run
the pytest artifact checks, including isolated wheel/sdist installs outside the
checkout. These checks require `uv` on `PATH`. CI also tests local artifacts
with uvx and pipx before publishing.

Before the first PyPI release, use a local build to try the tool:

```bash
uvx --from ./tools/mpstubs mpstubs --help
```

For an existing stale local `uvx` cache, refresh this package once:

```bash
uvx --refresh-package mpstubs --from ./tools/mpstubs mpstubs
```

The local package cache tracks changes to the source, scaffold files, template,
and repository JSON.

## Publishing

The dedicated workflow is `.github/workflows/mpstubs.yml`.

1. Establish ownership of the `mpstubs` PyPI project (or configure a pending
   publisher for the first release).
2. Configure a PyPI Trusted Publisher with owner `Josverl`, repository
   `micropython-stubs`, workflow `mpstubs.yml`, and environment `pypi`.
3. Configure the repository's `pypi` environment and any desired approval rules.
4. Update `__version__` in `src/mpstubs/__init__.py` and refresh the bundled
   template with the development command above.
5. After review, run `just release-mpstubs`. It fetches `origin/main`, reads
   the committed version, and pushes a matching tag such as `mpstubs-v0.1.28`.
   Pushing the tag triggers publication.

The workflow requires the tag version to match package metadata, runs tool-only
checks, builds and verifies the wheel and sdist, then publishes those exact
artifacts using OIDC. No API token is needed. Pull requests and ordinary branch
pushes never publish.
