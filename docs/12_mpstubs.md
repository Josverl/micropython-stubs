(mpstubs-guide)=
# Set up a project with mpstubs

`mpstubs` is the preferred, simplest way to install MicroPython stubs in a
project and configure supported type checkers. It runs on your development
computer, not on the MicroPython board. It requires Python 3.9 or newer.

## Run or install mpstubs

:::{note}
`mpstubs` May not yet have been published to PyPI. The PyPI commands below will
work after its first release. Until then, run it from a checkout of this
repository with [uv](https://docs.astral.sh/uv/):

```bash
# From the root of the micropython-stubs checkout
uvx --from ./tools/mpstubs mpstubs
```

Select your project folder in the interactive form, or pass its path as the
first argument, for example `mpstubs /path/to/project`.
:::

Once published, run it without a permanent installation:

```bash
uvx mpstubs
# or
pipx run mpstubs
```

Alternatively, install it for repeated use:

```bash
uv tool install mpstubs
# or
pipx install mpstubs
# or, in a Python virtual environment
pip install mpstubs
```

Then run `mpstubs`, or `python -m mpstubs` from the environment where it was
installed. For the options below, prepend `uvx` when running without installing
the tool, or use `uvx --from ./tools/mpstubs mpstubs` from a checkout.

## Interactive setup

Run `mpstubs` with no arguments in a terminal to open the interactive form:

1. Choose the **project folder**, by typing its path or using **Browse**.
   The default, `.`, is the current directory. A new path is created only
   when setup is applied.
2. Search the tree by port, board, library, or package name. Under
   **MicroPython-stubs**, expand **MicroPython** for ports and boards or
   **Libraries** for portless packages such as the MicroPython standard
   library stubs. The selected package is marked `[*]` and revealed in the
   tree. Search filters may temporarily hide it.
3. Select the stub package version. The latest released version in the
   bundled package list is selected by default; preview versions can also be
   listed. Choose a version matching your board's MicroPython firmware.
4. Choose the source code location and any of Pyright, mypy, Pyrefly, Ruff,
   Ty, or Zuban. Existing checker sections are preselected; otherwise Pyright
   is selected. Clear all checkboxes to skip checker configuration.
5. Toggle **Add basic project scaffold** and **Update .gitignore** as needed,
   then select **Apply**. The scaffold defaults on for new or empty folders and
   off for nonempty folders. Progress
   appears in the output panel. The UI closes with a summary on success;
   errors remain visible until closed.

Use Tab and Shift+Tab to move between controls, arrow keys to navigate the tree,
Space to toggle checkboxes, and Enter to select or activate a control. Escape
or Ctrl+C cancels. Cancelling setup waits for cleanup, then exits with a
warning; it does not undo changes already made. On Windows, child processes
started by the installer may continue running.

When a project already has one recognizable MicroPython stub requirement in
`[project.optional-dependencies].stubs`, its package is preselected. Existing
checker settings are preserved unless `--force` is used.

## Command-line setup

Supply a package and a checker to run without the interactive form:

```bash
mpstubs . --package micropython-rp2-stubs --version "v1.28.0.*" --type-checker pyright --target typings --update-gitignore always
```

`--type-checker` accepts one checker in command-line mode; use the interactive
form to select multiple checkers. A previously saved package can replace
`--package`. If a package or checker choice is missing, the interactive form
opens; a non-interactive session instead reports an error.

| Option | Purpose |
| --- | --- |
| `PATH` | Optional positional project folder; defaults to `.`. |
| `--package NAME` | Exact stub package name; otherwise use the project's saved stubs requirement. |
| `--version VERSION` | MicroPython stub version or wildcard, such as `1.28.0` or `v1.28.0.*`. Otherwise use the saved version, or the default shown by `--help`. A numeric version selects its post-releases too. |
| `--target PATH` | Stub installation directory, relative to the project folder unless absolute; defaults to `typings`. |
| `--type-checker NAME` | Configure one checker, or use `none` to skip `pyproject.toml` changes. |
| `--update-gitignore ask\|always\|never` | Ask, add `typings*`, or leave `.gitignore` unchanged. In a non-interactive session, `ask` skips the update with a warning. |
| `--scaffold` / `--no-scaffold` | Enable or disable the basic project scaffold, overriding the automatic default. |
| `--force` | Replace existing selected checker sections with the recommended settings. |

Run `mpstubs --help` for the current defaults and options. The version option
refers to the **MicroPython stubs**, not the `mpstubs` tool. Although `--help`
lists `stable`, that value is not currently accepted; use a version or
wildcard instead.

## What setup changes

- Installs the selected stub package and its dependencies in the target
  directory, normally `typings`. This is not the tool's own environment.
- When checkers are selected, creates or updates `pyproject.toml` with their
  configuration and a `stubs` optional dependency. With no checkers selected,
  it does not change `pyproject.toml`.
- Creates the selected source directory if necessary and optionally adds
  `typings*` to `.gitignore`.
- If scaffolding is enabled, creates `lib/` and a minimal `main.py` in the
  selected source directory, plus a project-root run script: `runme.ps1` on
  Windows or `runme.sh` on POSIX systems. Existing files are never overwritten.
- When Ty is selected, generates a separate Ty-compatible stdlib typeshed.
  See the [static type checking notes](22_static_type_checking.md) for the
  current Ty limitation.

## Run the scaffold

Install [mpremote](https://docs.micropython.org/en/latest/reference/mpremote.html).
It selects a connected device automatically, so connect only the intended board:

```bash
./runme.sh
```

```powershell
.\runme.ps1
```

The generated script mounts the selected source directory and runs its `main.py`
in the same mpremote session. It resolves the source relative to the project root,
even when launched from another working directory.

The tool bundles its package list and configuration templates; update `mpstubs`
to get a newer snapshot. It does not install type-checker executables or editor
extensions. Stub installation uses the first available installer on `PATH`:
`uv`, `pipx` running pip, then `pip`. Installation needs access to a package
index or a suitable local cache; entries in the bundled list, particularly
previews, are not a guarantee that a package is available from your index.

For manual installation and editor-specific steps, see
[Install the stubs](11_install_stubs.md), [VS Code](22_vscode.md), and
[PyCharm](24_pycharm.md).
