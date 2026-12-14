# MicroPython Stubs: Agent Guide

## Project

This repository provides MicroPython type stubs for IDE completion, documentation,
and static type checking across firmware versions, ports, and boards. Most files
are `.pyi` declarations, not executable Python.

### Upstream References

- [micropython/micropython](https://github.com/micropython/micropython): language
  implementation, firmware, and documentation for verifying MicroPython APIs.
- [micropython/micropython-lib](https://github.com/micropython/micropython-lib):
  MicroPython libraries and their source implementations.
- [Josverl/micropython-stubber](https://github.com/Josverl/micropython-stubber):
  tooling used to create these stubs, including the `stubber` CLI for generation
  and packaging. Fix generation bugs there rather than patching every generated
  copy here.

## Repository Map

| Location | Purpose |
| --- | --- |
| [reference/](reference/) | Maintained reference stubs, including MicroPython, stdlib, and PyScript inputs |
| [stubs/](stubs/) | Generated MCU, frozen, documentation, and merged stub sets |
| [publish/](publish/) | Built stub distributions, plus package-specific build inputs |
| [tests/quality_tests/](tests/quality_tests/) | Consumer snippets and parametrized type-checker tests |
| [mip/](mip/) | Runtime typing modules and compiled `.mpy` artifacts |
| [tools/mpstubs/](tools/mpstubs/) | Separately configured CLI for installing stubs and configuring type checkers |
| [scripts/](scripts/) | Analysis and metadata maintenance scripts |
| [data/](data/) | Package metadata and publishing databases |
| [docs/](docs/) | Sphinx/MyST documentation and board explorer assets |
| [repos/](repos/) | Local upstream checkouts used during generation |

## Editing Stubs

- Locate the maintained input before editing. Do not hand-patch generated copies
  under `stubs/` or generated package contents under `publish/`; use the relevant
  reference input, package build source, or generator.
- Read surrounding declarations, sibling stubs, re-exports, and consuming
  snippets before changing an API. Preserve firmware-, port-, and board-specific
  differences.
- Keep `.pyi` files declarative; do not add runtime implementations. Preserve
  useful documentation and MicroPython-specific defaults.
- Prefer precise types, overloads, and protocols over adding `Any` to hide errors.
  Flag intentional changes to exported names, signatures, or overload behavior.
- Keep stub syntax compatible with Python 3.9, the Ruff target. Root project
  tooling requires Python 3.10+; subprojects can have their own requirements.
- Use dotted versions for CLI arguments (`v1.28.0`) and flattened versions in
  generated paths (`v1_28_0`). Check existing names rather than guessing.

## Development and Validation

Use the existing project environment and `uv` workflow. Dependencies and tool
settings live in [pyproject.toml](pyproject.toml); common generation, build, and
test recipes are in [justfile](justfile). Inspect recipes before running them:
some publish packages, create tags, or push Git history.

- Use Ruff for formatting and linting, with a 140-character line limit.
  Repository exceptions intentionally allow stub docstrings and actual defaults.
- Use pytest for tests. Add focused consumer cases in the relevant `feat_*` or
  `check_*` folder when changing typing behavior.
- Validate stub changes with both Pyright and mypy through the quality suite.
  Use `assert_type` for inference expectations and unused-ignore checking for
  expected errors.
- Run the smallest relevant test selection. For example:

  ```bash
  uv run pytest tests/quality_tests/test_snippets.py -m snippets --stable-only -k "local and rp2 and (pyright or mypy)" -n 0
  ```

  Adapt the version, board, feature, and test file to the change. Use collected
  test IDs when targeting a particular version; do not assume `--stable-only`
  selects an older release.
- The quality harness installs isolated stubs into snippet `typings/` folders.
  Root Pyright settings primarily target `scratch/`, so a root-only checker run
  is not a substitute for consumer tests. See the
  [quality test guide](tests/quality_tests/readme.md) for caching and selectors.
- For `mpstubs` changes, use its own
  [configuration](tools/mpstubs/pyproject.toml) and tests, not the root stub
  checker configuration.
- Changes to runtime modules in `mip/` may require rebuilding their `.mpy`
  counterparts. Follow the pinned compiler requirement in the root manifest
  and validate with `tests/quality_tests/test_mip_modules.py`.
- Documentation-only edits do not need the stub quality suite.

## Metadata and Documentation

- Treat checked-in package databases such as `data/all_packages.db` as read-only.
  They are maintained by publishing tooling and are not easily regenerated.
- Prefer [all_modules.json](all_modules.json) and
  [data/stub-packages.json](data/stub-packages.json) for read-only metadata queries.
  These files are large; use targeted queries rather than loading them wholesale.
- Regenerate module listings with
  [scripts/update_all_modules.py](scripts/update_all_modules.py) and documentation
  listings with [docs/update_docs.py](docs/update_docs.py) only when needed.
- Update directly related documentation when behavior or supported APIs change.

## Task Tracking

Use Beads (`bd`) for durable tasks and shared project memory. Read the
[Beads skill](.agents/skills/beads/SKILL.md) for session startup, issue workflow,
machine setup, sync, and recovery. Beads-only remote synchronization is
authorized; source Git commits, pulls, pushes, releases, and publishing require
explicit authorization.

## Working Safely

- Preserve unrelated working-tree changes and avoid broad generated-file churn.
- Use non-interactive commands. Avoid interactive editors and confirmation
  prompts; use explicit non-interactive flags where needed.
- On WSL, build on the native Linux filesystem, not a mounted Windows drive.
- Report changed files, validation results, intentional typing-surface changes,
  and any blocked steps at handoff. Do not claim checks or sync succeeded unless
  verified.
