from __future__ import annotations

import argparse
import re
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Optional

from rich.highlighter import Highlighter
from rich.text import Text
from textual import events
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.content import Content
from textual.screen import ModalScreen
from textual.widgets import Button, Checkbox, Header, Input, Label, ListItem, ListView, RichLog, Select, Static, Tree
from textual.widgets.tree import TreeNode
from textual.worker import Worker, WorkerState

if TYPE_CHECKING:
    from .cli import StubPackage

_STDLIB_PACKAGE = "micropython-stdlib-stubs"
_STDLIB_NOTE = "automatically included by all board stubs"


class _OutputHighlighter(Highlighter):
    _path_start = r"(?:[a-zA-Z]:[\\/]|\\\\[^\\\s]+\\|/(?!/)|~[\\/]|\.{1,2}[\\/])"
    _quoted_path = re.compile(rf"""(["'])({_path_start}[^"'\r\n]*)\1""")
    _path = re.compile(rf"""(?<![\w/\\]){_path_start}[^\s"'<>|]*""")

    def __init__(self, path_color: str) -> None:
        self.path_color = path_color

    def highlight(self, text: Text) -> None:
        quoted_paths = list(self._quoted_path.finditer(text.plain))
        for match in quoted_paths:
            text.stylize(self.path_color, *match.span(2))
        for match in self._path.finditer(text.plain):
            if not any(quoted.start(2) <= match.start() < quoted.end(2) for quoted in quoted_paths):
                text.stylize(self.path_color, *match.span())


class _CheckerCheckbox(Checkbox):
    @property
    def _button(self) -> Content:
        # Textual's default renders X in both states and changes only its color.
        return Content.assemble(("[X]" if self.value else "[ ]", self.get_visual_style("toggle--button")))


@dataclass(frozen=True)
class SetupRequest:
    project_dir: str
    source_location: str
    checkers: list[str]
    package_name: str
    version: str
    gitignore_mode: str


class _Confirmation(ModalScreen[bool]):
    BINDINGS = [("escape", "cancel", "Cancel")]

    def __init__(self, message: str, *, confirm_label: str = "Apply", cancel_label: str = "Go back") -> None:
        super().__init__(classes="confirmation-screen")
        self.message = message
        self.confirm_label = confirm_label
        self.cancel_label = cancel_label

    def compose(self) -> ComposeResult:
        with Vertical(id="confirmation"):
            yield Static(self.message, id="confirmation-message")
            with Horizontal(id="confirmation-buttons"):
                yield Button(self.confirm_label, variant="success", id="confirm")
                yield Button(self.cancel_label, id="dismiss")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.dismiss(event.button.id == "confirm")

    def on_key(self, event: events.Key) -> None:
        if event.key == "ctrl+c":
            event.stop()
            self.dismiss(False)

    def action_cancel(self) -> None:
        self.dismiss(False)


class _DirectoryBrowser(ModalScreen[Optional[str]]):
    BINDINGS = [("escape", "cancel", "Cancel")]

    def __init__(self, start: str) -> None:
        super().__init__()
        candidate = Path(start).expanduser()
        if not candidate.is_dir():
            candidate = Path.cwd()
        self.current = candidate.resolve()
        self._entries: list[Path | None] = []

    def compose(self) -> ComposeResult:
        with Vertical(id="directory-browser"):
            yield Label("Choose a project folder")
            yield Static(str(self.current), id="directory-current")
            yield Static("", id="directory-error")
            yield Input(placeholder="Filter folders", id="directory-search")
            yield ListView(id="directories")
            with Horizontal(id="directory-buttons"):
                yield Button("Use this folder (.)", variant="success", id="choose-directory")
                yield Button("Cancel", id="cancel-directory")

    def on_mount(self) -> None:
        self._refresh()
        self.query_one("#directory-search", Input).focus()

    def _refresh(self) -> None:
        self.query_one("#directory-current", Static).update(str(self.current))
        view = self.query_one("#directories", ListView)
        view.clear()
        self._entries = [None]
        view.append(ListItem(Static("..", markup=False)))
        try:
            query = self.query_one("#directory-search", Input).value.casefold().strip()
            folders = sorted(
                (entry for entry in self.current.iterdir() if entry.is_dir() and query in entry.name.casefold()),
                key=lambda entry: entry.name.casefold(),
            )
        except OSError as exc:
            self.query_one("#directory-error", Static).update(f"Cannot list {self.current}: {exc}")
            self.query_one("#choose-directory", Button).disabled = True
            folders = []
        else:
            self.query_one("#directory-error", Static).update("")
            self.query_one("#choose-directory", Button).disabled = False
        for folder in folders:
            self._entries.append(folder)
            view.append(ListItem(Static(folder.name + "/", markup=False)))

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        if event.list_view.id != "directories":
            return
        index = event.index
        if index == 0:
            self.current = self.current.parent
        elif index < len(self._entries):
            folder = self._entries[index]
            if folder is not None:
                self.current = folder
        self.query_one("#directory-search", Input).value = ""
        self._refresh()

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id == "directory-search":
            self._refresh()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "choose-directory":
            self.dismiss("." if self.current == Path.cwd() else str(self.current))
        elif event.button.id == "cancel-directory":
            self.dismiss(None)

    def on_key(self, event: events.Key) -> None:
        if event.key == "ctrl+c":
            event.stop()
            self.dismiss(None)

    def action_cancel(self) -> None:
        self.dismiss(None)


class _GitignoreConfirmation(App[bool]):
    CSS = """
    Screen { align: center middle; }
    #confirmation { width: 70; height: auto; max-width: 90%; border: round $accent; padding: 1 2; background: $surface; }
    #confirmation-buttons { height: 3; align-horizontal: right; }
    #confirmation-buttons Button { margin-left: 1; }
    """

    def __init__(self, message: str) -> None:
        super().__init__()
        self.message = message

    def compose(self) -> ComposeResult:
        with Vertical(id="confirmation"):
            yield Static(self.message)
            with Horizontal(id="confirmation-buttons"):
                yield Button("Yes", variant="success", id="confirm")
                yield Button("No", id="dismiss")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.exit(event.button.id == "confirm")

    def on_key(self, event: events.Key) -> None:
        if event.key in {"ctrl+c", "escape"}:
            event.stop()
            self.exit(False)


class SetupApp(App[int]):
    """Interactive package and project configuration flow."""

    TITLE = "mpstubs - Configure your project to use the MicroPython stubs."

    CSS = """
    Screen.setup-screen {
        layout: grid;
        grid-size: 1 4;
        grid-rows: 1 1fr 3 8;
    }
    .confirmation-screen { align: center middle; }
    Input > .input--placeholder { color: $foreground; }
    #title { dock: none; height: 1; background: $primary; color: white; text-style: bold; }
    #title HeaderIcon, #title HeaderClockSpace { width: 3; }
    #workspace {
        height: 1fr;
        layout: grid;
        grid-size: 2 1;
        grid-columns: 1fr 1fr;
    }
    #browser, #settings-scroll { height: 1fr; border: round $accent; padding: 0 1; }
    #browser { border: round $primary; }
    #settings-scroll { scrollbar-size: 1 1; }
    #project-row { height: 3; }
    #project-dir { width: 1fr; min-width: 1; }
    #packages { height: 1fr; }
    #packages > .tree--guides,
    #packages > .tree--guides-hover,
    #packages > .tree--guides-selected { color: $primary; }
    #packages:focus > .tree--guides,
    #packages:focus > .tree--guides-hover,
    #packages:focus > .tree--guides-selected { color: $primary; }
    #packages:focus > .tree--cursor { color: white; background: $primary; text-style: bold; }
    #packages:focus:nocolor > .tree--cursor { text-style: reverse bold; }
    #checkers { height: auto; }
    #checkers Checkbox > .toggle--button { color: $foreground; background: $surface; text-style: bold; }
    #checkers Checkbox.-on > .toggle--button { color: $foreground; background: $surface; }
    #actions { height: 3; align-horizontal: right; }
    #actions Button { margin-left: 1; }
    #output-panel { height: 8; border: round $primary; }
    #output { height: 1fr; }
    #confirmation, #directory-browser { width: 80; height: auto; max-height: 90%; max-width: 90%; border: round $accent; padding: 1 2; background: $surface; }
    #confirmation-buttons, #directory-buttons { height: 3; align-horizontal: right; }
    #confirmation-buttons Button, #directory-buttons Button { margin-left: 1; }
    #directories { height: 1fr; max-height: 20; }
    """
    BINDINGS = [("escape", "cancel", "Cancel"), ("ctrl+c", "cancel", "Cancel")]

    def __init__(
        self,
        packages: list[StubPackage],
        args: argparse.Namespace,
        apply: Callable[[SetupRequest, Callable[[str], None], threading.Event], None],
    ) -> None:
        super().__init__()
        from . import cli

        self._cli = cli
        self.packages = packages
        self.args = args
        self.apply_callback = apply
        self.cancel_event = threading.Event()
        self._worker = None
        self._busy = False
        self._ui_ready = False
        self._terminal = False
        self._result = 1
        self._project_defaults_error: str | None = None
        self._saved_package_warning: str | None = None
        self._package_locked = bool(args.package)
        self._version_locked = bool(args.version)
        self._checker_locked = bool(args.type_checker and args.type_checker.strip())
        self._gitignore_locked = args.update_gitignore in {"always", "never"}
        self._gitignore_default = args.update_gitignore if self._gitignore_locked else "always"

        template = cli._load_pyproject_template()
        self._template_checkers = cli.ordered_type_checker_choices(cli.available_type_checkers(cli.extract_tool_sections(template)))
        self._package_names = self._available_package_names()
        self._package = ""
        self._version = ""
        self._version_choices: list[str] = []
        self._source_choices: list[str] = [cli.DEFAULT_SOURCE_LOCATION, "."]
        self._checker_defaults: set[str] = set()
        self._output_lines: list[str] = []
        self._refresh_defaults(str(args.project_dir), initial=True)

    def compose(self) -> ComposeResult:
        yield Header(id="title")
        with Horizontal(id="workspace"):
            with Vertical(id="browser") as browser:
                browser.border_title = "Boards"
                yield Input(placeholder="Search port, board or package", id="search")
                yield Tree("MicroPython", id="packages")
            with VerticalScroll(id="settings-scroll"):
                yield Label("Project folder")
                with Horizontal(id="project-row"):
                    yield Input(value=str(self.args.project_dir), id="project-dir")
                    yield Button("Browse", id="browse")
                yield Label("Source code location")
                yield Select(
                    [(name, name) for name in self._source_choices],
                    value=self._source_choices[0],
                    id="source-location",
                    allow_blank=False,
                )
                yield Label("Static type checkers")
                with Vertical(id="checkers"):
                    for checker in self._template_checkers:
                        yield _CheckerCheckbox(checker, value=checker in self._checker_defaults, id=f"checker-{checker}")
                yield Label("Selected package")
                yield Static(self._package or "None", id="selected-package")
                yield Label("Selected package version")
                yield Select(
                    [(version, version) for version in self._version_choices] or [("No version available", "")],
                    value=self._version or "",
                    id="version",
                    allow_blank=False,
                )
                yield Label("Update .gitignore")
                yield Select(
                    [("Add typings* (recommended)", "always"), ("Do not change .gitignore", "never")],
                    value=self._gitignore_default,
                    id="gitignore-mode",
                    allow_blank=False,
                )
                yield Static("", id="status")
        with Horizontal(id="actions"):
            yield Button("Apply", variant="success", id="apply")
            yield Button("Cancel", id="cancel")
        with Vertical(id="output-panel"):
            yield Label("Output")
            yield RichLog(id="output", wrap=True, highlight=True, markup=False)

    def on_mount(self) -> None:
        self._ui_ready = True
        self.screen.add_class("setup-screen")
        self.watch(self.query_one("#packages", Tree), "hover_line", self._update_package_tooltip, init=False)
        self._render_packages()
        self._sync_controls()
        self._adapt_layout(self.size.width, self.size.height)
        self.query_one("#search", Input).focus()
        for line in self._output_lines:
            self._write_output(line)
        self._output_lines.clear()

    def on_resize(self, event: events.Resize) -> None:
        self._adapt_layout(event.size.width, event.size.height)

    def _adapt_layout(self, width: int, height: int) -> None:
        if not self.is_mounted:
            return
        workspace = self.query_one("#workspace", Horizontal)
        if width < 90:
            workspace.styles.grid_size_columns = 1
            workspace.styles.grid_size_rows = 2
            workspace.styles.grid_columns = "1fr"
            workspace.styles.grid_rows = "1fr 1fr"
        else:
            workspace.styles.grid_size_columns = 2
            workspace.styles.grid_size_rows = 1
            workspace.styles.grid_columns = "1fr 1fr"
            workspace.styles.grid_rows = "1fr"
        output_height = max(1, height // 2) if self._busy or self._terminal else (5 if height < 28 else 8)
        workspace.screen.styles.grid_rows = f"1 1fr 3 {output_height}"
        self.query_one("#output-panel", Vertical).styles.height = output_height

    def _available_package_names(self) -> list[str]:
        candidates = self.packages
        if self.args.version:
            candidates = self._cli.filter_packages_by_version(candidates, self.args.version)
        return sorted({package.package for package in candidates}, key=self._cli.package_sort_key)

    def _refresh_defaults(self, project_dir: str, *, initial: bool = False) -> None:
        project_dir = str(Path(project_dir).expanduser())
        output_token = self._cli._output.set(self._write_output)
        try:
            saved = self._cli.read_project_stub_requirement(project_dir)
            self._checker_defaults = self._cli.read_project_type_checkers(project_dir, self._template_checkers)
            if not self._checker_defaults and "pyright" in self._template_checkers:
                self._checker_defaults = {"pyright"}
            self._project_defaults_error = None
        except (OSError, ValueError) as exc:
            saved = None
            self._checker_defaults = {"pyright"} if "pyright" in self._template_checkers else set()
            self._project_defaults_error = str(exc)
        finally:
            self._cli._output.reset(output_token)
        try:
            self._source_choices = self._cli.source_location_choices(project_dir)
        except OSError as exc:
            self._source_choices = [self._cli.DEFAULT_SOURCE_LOCATION, "."]
            self._project_defaults_error = f"Cannot list source folders in {project_dir}: {exc}"
        if not self._source_choices:
            self._source_choices = [self._cli.DEFAULT_SOURCE_LOCATION, "."]

        saved_name = saved[0] if saved else None
        self._saved_package_warning = None
        if saved_name and not any(name.lower() == saved_name.lower() for name in self._package_names):
            self._saved_package_warning = f"Saved package '{saved_name}' is unavailable; choose an available package."
        if not self._package_locked:
            preferred = next(
                (name for name in self._package_names if saved_name and name.lower() == saved_name.lower()),
                None,
            )
            self._package = preferred or ""
        elif self.args.package:
            self._package = self.args.package
        self._set_versions()

        if self._checker_locked:
            selected = (self.args.type_checker or "").strip().lower()
            self._checker_defaults = set() if selected == "none" else {selected}
        if initial:
            return
        if self.is_mounted:
            self._sync_defaults_in_widgets()

    def _set_versions(self) -> None:
        candidates = [pkg for pkg in self.packages if pkg.package.lower() == self._package.lower()]
        if self.args.version:
            candidates = self._cli.filter_packages_by_version(candidates, self.args.version)
        versions = sorted({pkg.version for pkg in candidates}, key=lambda value: self._cli._version_key(value))
        if self.args.version:
            matching = self._cli.filter_packages_by_version(candidates, self.args.version)
            chosen = max(matching, key=lambda pkg: self._cli._version_key(pkg.version)).version if matching else ""
        else:
            stable = [version for version in versions if "preview" not in version.lower()]
            chosen = max(stable or versions, key=self._cli._version_key) if versions else ""
        if versions and all("preview" in version.lower() for version in versions):
            self._write_output(f"Preview-only package: no released versions available for {self._package}.")
        self._version_choices = versions
        self._version = chosen

    def _sync_controls(self) -> None:
        if not self.is_mounted:
            return
        self.query_one("#project-dir", Input).disabled = self._busy
        self.query_one("#browse", Button).disabled = self._busy
        self.query_one("#source-location", Select).disabled = self._busy
        self.query_one("#version", Select).disabled = self._busy or self._version_locked
        self.query_one("#gitignore-mode", Select).disabled = self._busy or self._gitignore_locked
        self.query_one("#packages", Tree).disabled = self._busy or self._package_locked
        self.query_one("#search", Input).disabled = self._busy
        self.query_one("#apply", Button).disabled = self._busy
        for checker in self._template_checkers:
            self.query_one(f"#checker-{checker}", Checkbox).disabled = self._busy or self._checker_locked
        if self._project_defaults_error:
            self.query_one("#status", Static).update(f"Project defaults unavailable: {self._project_defaults_error}")
        elif self._saved_package_warning:
            self.query_one("#status", Static).update(self._saved_package_warning)
        else:
            self.query_one("#status", Static).update("")

    def _sync_defaults_in_widgets(self) -> None:
        source = self.query_one("#source-location", Select)
        source.set_options([(name, name) for name in self._source_choices])
        source.value = self._source_choices[0]
        for checker in self._template_checkers:
            self.query_one(f"#checker-{checker}", Checkbox).value = checker in self._checker_defaults
        self._refresh_version_widget()
        self._render_packages()
        self._sync_controls()

    def _refresh_version_widget(self) -> None:
        self.query_one("#selected-package", Static).update(self._package or "None")
        widget = self.query_one("#version", Select)
        options = [(version, version) for version in self._version_choices] or [("No version available", "")]
        widget.set_options(options)
        widget.value = self._version if self._version in self._version_choices else ""

    def _render_packages(self) -> None:
        if not self.is_mounted:
            return
        query = self.query_one("#search", Input).value.casefold().strip()
        tree = self.query_one("#packages", Tree)
        tree.clear()
        tree.hover_line = -1
        tree.tooltip = None
        tree.root.expand()
        candidates = self.packages
        if self.args.version:
            candidates = self._cli.filter_packages_by_version(candidates, self.args.version)
        grouped: dict[str, dict[str, list[StubPackage]]] = {}
        for package in candidates:
            grouped.setdefault(package.port, {}).setdefault(package.package, []).append(package)

        first_match: TreeNode[str] | None = None
        selected: TreeNode[str] | None = None
        for port in sorted(grouped, key=lambda value: (not bool(value), value.casefold())):
            port_label = port or "Libraries"
            entries = []
            for name in sorted(grouped[port], key=self._cli.package_sort_key):
                records = grouped[port][name]
                matching_boards = [record for record in records if query and query in record.board.casefold()]
                if query and query not in port_label.casefold() and query not in name.casefold() and not matching_boards:
                    continue
                record = max(matching_boards or records, key=lambda item: self._cli._version_key(item.version))
                entries.append((name, record.board or "default"))
            if not entries:
                continue
            branch = tree.root.add(port_label, expand=bool(query))
            for name, board in entries:
                leaf = branch.add_leaf(f"{board} / {name}", data=name)
                if first_match is None:
                    first_match = leaf
                if name.lower() == self._package.lower():
                    selected = leaf
        if query:
            target = selected or first_match

            def focus_match() -> None:
                if target is not None and target.parent is not None and target.parent.parent is tree.root:
                    tree.move_cursor(target)

            tree.call_after_refresh(focus_match)

    def _update_package_tooltip(self, line: int) -> None:
        tree = self.query_one("#packages", Tree)
        node = tree.get_node_at_line(line) if line >= 0 else None
        tree.tooltip = _STDLIB_NOTE if node is not None and node.data == _STDLIB_PACKAGE else None

    def _write_output(self, message: str) -> None:
        if not self._ui_ready:
            self._output_lines.append(message)
            return
        output = self.query_one("#output", RichLog)
        output.highlighter = _OutputHighlighter("#005080" if output.background_colors[1].brightness >= 0.5 else "#82cfff")
        output.write(message)

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id == "search":
            self._render_packages()
        elif event.input.id == "project-dir":
            self._refresh_defaults(event.value)

    def on_tree_node_selected(self, event: Tree.NodeSelected[str]) -> None:
        if event.node.tree.id != "packages" or self._package_locked or self._busy or event.node.data is None:
            return
        self._package = event.node.data
        self._set_versions()
        self._refresh_version_widget()

    def on_select_changed(self, event: Select.Changed) -> None:
        if event.select.id == "version" and event.value is not Select.NULL and event.value:
            self._version = str(event.value)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        button_id = event.button.id
        if button_id == "browse" and not self._busy:
            self.push_screen(_DirectoryBrowser(self.query_one("#project-dir", Input).value), self._directory_chosen)
        elif button_id == "apply" and not self._busy:
            if self._terminal:
                self.exit(self._result)
            else:
                self._begin_confirmation()
        elif button_id == "cancel":
            self.exit(self._result) if self._terminal else self.action_cancel()

    def _directory_chosen(self, path: str | None) -> None:
        if path is not None:
            self.query_one("#project-dir", Input).value = path

    def _build_request(self) -> SetupRequest:
        project_dir = self.query_one("#project-dir", Input).value.strip()
        if not project_dir or not Path(project_dir).expanduser().is_dir():
            raise ValueError("Choose an existing project folder.")
        project_dir = str(Path(project_dir).expanduser())
        if self._project_defaults_error:
            raise ValueError(self._project_defaults_error)
        selected_name = self.args.package if self._package_locked else self._package
        if not selected_name or not any(pkg.package.lower() == selected_name.lower() for pkg in self.packages):
            raise ValueError("Select an available stub package.")
        selected_version = self.args.version or self._version
        if not selected_version:
            raise ValueError("Select an available package version.")
        candidates = [pkg for pkg in self.packages if pkg.package.lower() == selected_name.lower()]
        if not self._cli.filter_packages_by_version(candidates, selected_version):
            raise ValueError(f"Version '{selected_version}' is not available for {selected_name}.")
        source_location = str(self.query_one("#source-location", Select).value)
        if source_location not in self._source_choices:
            raise ValueError("Select a valid source location.")
        checkers = (
            []
            if self._checker_locked and (self.args.type_checker or "").strip().lower() == "none"
            else [self.args.type_checker.strip().lower()]
            if self._checker_locked
            else [checker for checker in self._template_checkers if self.query_one(f"#checker-{checker}", Checkbox).value]
        )
        if any(checker not in self._template_checkers for checker in checkers):
            raise ValueError(f"Unsupported type checker: {', '.join(checkers)}")
        gitignore_mode = self.args.update_gitignore if self._gitignore_locked else str(self.query_one("#gitignore-mode", Select).value)
        if gitignore_mode not in {"always", "never"}:
            raise ValueError("Select a valid .gitignore setting.")
        return SetupRequest(
            project_dir=project_dir,
            source_location=source_location,
            checkers=checkers,
            package_name=selected_name,
            version=selected_version,
            gitignore_mode=gitignore_mode,
        )

    def _begin_confirmation(self) -> None:
        try:
            request = self._build_request()
        except (ValueError, OSError) as exc:
            self._write_output(f"Cannot apply setup: {exc}")
            self.query_one("#status", Static).update(str(exc))
            return
        summary = (
            f"Install {request.package_name} ({request.version}) in {request.project_dir}?\n"
            f"Source: {request.source_location}  |  Checkers: {', '.join(request.checkers) or 'none'}\n"
            f"Changes already completed will remain if setup is cancelled."
        )
        self.push_screen(_Confirmation(summary), lambda confirmed: self._confirmed(bool(confirmed), request))

    def _confirmed(self, confirmed: bool, request: SetupRequest) -> None:
        if not confirmed:
            self._write_output("Setup cancelled before applying changes; no files were written.")
            return
        self._busy = True
        self._adapt_layout(self.size.width, self.size.height)
        self.cancel_event.clear()
        self._sync_controls()
        self._write_output(f"Applying setup for {request.package_name} ({request.version})…")
        self._worker = self.run_worker(
            lambda: self._apply_worker(request),
            thread=True,
            exclusive=True,
            name="mpstubs-setup",
        )

    def _apply_worker(self, request: SetupRequest) -> str | None:
        def report(message: str) -> None:
            self.call_from_thread(self._write_output, str(message))

        failure: str | None = None
        try:
            self.apply_callback(request, report, self.cancel_event)
        except Exception as exc:
            failure = f"{type(exc).__name__}: {exc}"
        return failure

    def on_worker_state_changed(self, event: Worker.StateChanged) -> None:
        if event.worker is self._worker and event.state == WorkerState.SUCCESS:
            self._finish_apply(event.worker.result)

    def _finish_apply(self, failure: str | None) -> None:
        self._busy = False
        self._terminal = True
        self._result = 1 if self.cancel_event.is_set() or failure is not None else 0
        self._sync_controls()
        self.query_one("#apply", Button).label = "Close"
        self.query_one("#cancel", Button).label = "Close"
        self.query_one("#cancel", Button).disabled = False
        if self.cancel_event.is_set():
            self._write_output("Setup cancelled. Changes already made remain; no rollback was performed.")
            self.query_one("#status", Static).update("Setup cancelled; completed changes remain.")
        elif failure is not None:
            self._write_output(f"Setup failed: {failure}")
            self.query_one("#status", Static).update("Setup failed; see output.")
        else:
            self._write_output("Setup complete.")
            self.query_one("#status", Static).update("Setup complete.")

    def action_cancel(self) -> None:
        if self._busy:
            if not self.cancel_event.is_set():
                self.cancel_event.set()
                self._write_output("Cancellation requested. Waiting for setup to stop; completed changes will remain.")
            self.query_one("#cancel", Button).disabled = True
            self.query_one("#cancel", Button).label = "Waiting…"
            return
        if self._terminal:
            self.exit(self._result)
            return
        if not self._terminal:
            self.cancel_event.set()
            self._write_output("Setup cancelled before applying changes; no files were written.")
            self.exit(1)

    def on_key(self, event: events.Key) -> None:
        if event.key == "ctrl+c":
            event.stop()
            self.action_cancel()


def run_ui(
    packages: list[StubPackage],
    args: argparse.Namespace,
    apply: Callable[[SetupRequest, Callable[[str], None], threading.Event], None],
) -> int:
    try:
        result = SetupApp(packages, args, apply).run()
        return int(result) if result is not None else 1
    except KeyboardInterrupt:
        return 1


def confirm_gitignore(project_dir: Path, pattern: str) -> bool:
    message = f"Add '{pattern}' to {project_dir / '.gitignore'} to avoid committing installed stubs?"
    try:
        return bool(_GitignoreConfirmation(message).run())
    except KeyboardInterrupt:
        return False


__all__ = ["SetupRequest", "confirm_gitignore", "run_ui"]
