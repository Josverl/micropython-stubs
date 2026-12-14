# mpstubs

A lightweight interactive tool for installing MicroPython stubs and configuring
your project's type checker. Requires Python 3.9 or newer and `textual`;
Python 3.9/3.10 also use the small `tomli` package to read TOML.

## Run or install

Run without permanently installing the tool:

```bash
uvx mpstubs
# or
pipx run mpstubs
```

Install the command for repeated use:

```bash
uv tool install mpstubs
# or
pipx install mpstubs
# or, in a Python virtual environment:
pip install mpstubs
```

Then run `mpstubs` (or `python -m mpstubs` in the environment where it is
installed). Use `mpstubs --help` to see all options.

The interactive terminal UI provides a searchable port/board tree, project and
checker settings, version selection, and a setup output panel. Under the
MicroPython-stubs root, MicroPython contains collapsed ports and Libraries
contains portless packages such as the standard library stubs. Searching a
port, board, library, or package opens matching branches. Select a package
entry to choose it; `[*]` marks the selection in the tree. The tool can update
`pyproject.toml` and `.gitignore`, install stubs into `typings`, and generate a
Ty-compatible stdlib typeshed when needed. Choose the project folder by typing
its path or using Browse to filter and navigate directories; `.` means the
current folder. Pass a project path as the first argument to preselect it:
`mpstubs /path/to/project`.
You can enter a new project folder path; it is created when setup is applied.
Hover over `micropython-stdlib-stubs` to see that board stubs include it
automatically.
Existing checker settings are preserved unless you pass `--force`.
Select any of Pyright, mypy, Pyrefly, Ruff, Ty, and Zuban. Leave all checkboxes
unchecked to skip checker configuration. Existing checker sections in the
selected project's `pyproject.toml` are preselected; otherwise Pyright is
selected initially.

The **Add basic project scaffold** checkbox defaults on for a new or empty
project folder and off for a nonempty one. It adds `lib/` and a minimal
`main.py` in the selected source directory, plus a project-root run script:
`runme.ps1` on Windows or `runme.sh` on POSIX systems. Existing files are never
overwritten.

Use Tab and Shift+Tab to move between controls, arrow keys to navigate and
expand or collapse the port tree, Space to toggle checkboxes, and Enter to
select or activate a control. Escape or Ctrl+C cancels.

Setup runs inside the UI and expands the output panel to half the terminal
height to display progress and errors. Apply starts setup immediately; on
success the UI closes and prints a summary. Errors remain visible until closed.
Cancelling during setup waits for cleanup, then exits with a warning; changes
already made are not rolled back.
On Windows, cancellation stops the installer process, but child processes it
started may continue running.

If the selected project already has a MicroPython requirement in
`[project.optional-dependencies].stubs`, its package is preselected. After
choosing a package, choose its version; the latest available release is selected
by default. Preview versions are also offered. `--version` skips this question.
For non-interactive setup, the saved package and version remain defaults, and
`--package` and `--version` override them. With `--type-checker` supplied, a
saved package also allows setup without `--package` or an interactive form.

For example, configure Pyright without the interactive form:

```bash
mpstubs . --package micropython-rp2-stubs --version "v1.28.0.*" \
  --type-checker pyright --target typings \
  --update-gitignore always
```

`--version` selects the **MicroPython stub version**, not the tool version.
The startup banner displays the tool version. Omitting required selections
opens the interactive form and requires a terminal. To skip `pyproject.toml`
changes non-interactively, pass `--type-checker none`.
Use `--scaffold` or `--no-scaffold` to override the automatic scaffold default
in either CLI or interactive mode.

## Run a scaffolded project

Install [mpremote](https://docs.micropython.org/en/latest/reference/mpremote.html).
It selects a connected device automatically, so connect only the intended board.
For example:

```bash
./runme.sh
```

```powershell
.\runme.ps1
```

The generated script mounts the chosen source directory and runs its `main.py`
in the same mpremote session. The source path is resolved from the script's
location, so it also works when launched from another directory.
