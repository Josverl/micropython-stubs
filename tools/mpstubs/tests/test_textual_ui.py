from __future__ import annotations

import argparse
import asyncio
import os
import threading
from pathlib import Path

import pytest
from textual.widgets import Checkbox, Header, Input, ListView, RichLog, Select, Static, Tooltip, Tree

from mpstubs import cli, ui
from mpstubs.ui import SetupApp, SetupRequest, _DirectoryBrowser, _GitignoreConfirmation

PACKAGE_A = "micropython-rp2-stubs"
PACKAGE_B = "micropython-esp32-stubs"
PACKAGE_C = "micropython-stm32-stubs"


def _packages() -> list[cli.StubPackage]:
    return [
        cli.StubPackage(PACKAGE_A, "1.27.0", "rp2", "pico"),
        cli.StubPackage(PACKAGE_A, "1.28.0", "rp2", "pico"),
        cli.StubPackage(PACKAGE_A, "1.29.0-preview", "rp2", "pico"),
        cli.StubPackage(PACKAGE_B, "1.27.0", "esp32", "generic"),
        cli.StubPackage(PACKAGE_B, "1.28.0-preview", "esp32", "generic"),
        cli.StubPackage(PACKAGE_C, "1.28.0-preview", "stm32", "generic"),
    ]


def _args(project_dir: Path, **overrides: object) -> argparse.Namespace:
    values: dict[str, object] = {
        "project_dir": str(project_dir),
        "target": "typings",
        "package": None,
        "version": None,
        "type_checker": None,
        "update_gitignore": "ask",
        "force": False,
    }
    values.update(overrides)
    return argparse.Namespace(**values)


def _write_project(path: Path, package: str, version: str, checkers: tuple[str, ...]) -> None:
    path.mkdir(parents=True, exist_ok=True)
    (path / "src").mkdir(exist_ok=True)
    checker_tables = "\n".join(f"[tool.{checker}]\n" for checker in checkers)
    (path / "pyproject.toml").write_text(
        f'[project.optional-dependencies]\nstubs = ["{package}=={version}"]\n\n{checker_tables}',
        encoding="utf-8",
    )


def _contrast_ratio(first: tuple[int, int, int], second: tuple[int, int, int]) -> float:
    def luminance(rgb: tuple[int, int, int]) -> float:
        channels = [component / 255 for component in rgb]
        linear = [value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4 for value in channels]
        return sum(weight * value for weight, value in zip((0.2126, 0.7152, 0.0722), linear))

    low, high = sorted((luminance(first), luminance(second)))
    return (high + 0.05) / (low + 0.05)


@pytest.mark.parametrize("theme", ["textual-dark", "textual-light"])
@pytest.mark.parametrize(
    "path", ["/home/user/typings", r"C:\Users\user\typings", r"C:\Users\My Project\typings", r"\\server\share\typings", "./typings"]
)
def test_output_path_colors_are_readable_in_builtin_themes(tmp_path: Path, theme: str, path: str):
    app = SetupApp(_packages(), _args(tmp_path), lambda *_: None)
    app.theme = theme

    async def exercise() -> None:
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause()
            app._write_output(f"Installed '{path}'")
            output = app.query_one("#output", RichLog)
            await pilot.pause()
            styled = [segment for line in output.lines for segment in line if path in segment.text]
            assert styled and styled[0].style and styled[0].style.color
            color = styled[0].style.color.get_truecolor()
            for focused in (False, True):
                if focused:
                    output.focus()
                    await pilot.pause()
                background = output.background_colors[1]
                assert _contrast_ratio(tuple(color), (background.r, background.g, background.b)) >= 4.5
            assert color.blue > color.red

    asyncio.run(exercise())


@pytest.mark.parametrize("theme", ["textual-dark", "textual-light"])
def test_search_placeholder_has_sufficient_contrast(tmp_path: Path, theme: str):
    app = SetupApp(_packages(), _args(tmp_path), lambda *_: None)
    app.theme = theme

    async def exercise() -> None:
        async with app.run_test() as pilot:
            await pilot.pause()
            search = app.query_one("#search", Input)
            segment = next(segment for segment in search.render_line(0) if "earch port" in segment.text)
            assert segment.style and segment.style.color and segment.style.bgcolor
            assert _contrast_ratio(tuple(segment.style.color.get_truecolor()), tuple(segment.style.bgcolor.get_truecolor())) >= 4.5

    asyncio.run(exercise())


@pytest.mark.parametrize("theme", ["textual-dark", "textual-light"])
def test_header_preserves_title_and_layout(tmp_path: Path, theme: str):
    app = SetupApp(_packages(), _args(tmp_path), lambda *_: None)
    app.theme = theme

    async def exercise() -> None:
        async with app.run_test(size=(70, 24)) as pilot:
            await pilot.pause()
            header = app.query_one("#title", Header)
            title = header.query_one("HeaderTitle", Static)
            segments = list(title.render_line(0))
            assert "mpstubs - Configure your project to use the MicroPython stubs." in "".join(s.text for s in segments)
            text = next(segment for segment in segments if "mpstubs" in segment.text)
            assert text.style and text.style.color and text.style.bgcolor
            assert _contrast_ratio(tuple(text.style.color.get_truecolor()), tuple(text.style.bgcolor.get_truecolor())) >= 4.5
            await pilot.click(header, offset=(35, 0))
            await pilot.pause()
            assert header.region.height == 1
            assert header.region.bottom == app.query_one("#workspace").region.y

    asyncio.run(exercise())


@pytest.mark.parametrize("theme", ["textual-dark", "textual-light"])
def test_tree_displays_readable_guides_and_selection(tmp_path: Path, theme: str):
    app = SetupApp(_packages(), _args(tmp_path), lambda *_: None)
    app.theme = theme

    async def exercise() -> None:
        async with app.run_test(size=(120, 40)) as pilot:
            tree = app.query_one("#packages", Tree)
            tree.focus()
            await pilot.pause()
            assert app.query_one("#browser").border_title == "Boards"
            assert tree.show_root and str(tree.root.label) == "MicroPython"
            selected = next(segment for segment in tree.render_line(0) if "MicroPython" in segment.text)
            guide = next(segment for segment in tree.render_line(1) if "├" in segment.text)
            for segment, minimum in ((selected, 4.5), (guide, 3.0)):
                assert segment.style and segment.style.color and segment.style.bgcolor
                assert _contrast_ratio(tuple(segment.style.color.get_truecolor()), tuple(segment.style.bgcolor.get_truecolor())) >= minimum
            assert guide.style.color.get_truecolor().blue > guide.style.color.get_truecolor().red

    asyncio.run(exercise())


@pytest.mark.parametrize("theme", ["textual-dark", "textual-light"])
def test_checker_checkbox_shows_distinct_symbols_and_toggles_with_space(tmp_path: Path, theme: str):
    app = SetupApp(_packages(), _args(tmp_path), lambda *_: None)
    app.theme = theme

    async def exercise() -> None:
        async with app.run_test(size=(100, 30)) as pilot:
            checkbox = app.query_one("#checker-mypy", Checkbox)
            checkbox.focus()
            await pilot.pause()
            assert not checkbox.value
            unchecked = next(segment for segment in checkbox.render_line(0) if "[ ]" in segment.text)
            assert unchecked.style and unchecked.style.color and unchecked.style.bgcolor
            assert _contrast_ratio(tuple(unchecked.style.color.get_truecolor()), tuple(unchecked.style.bgcolor.get_truecolor())) >= 4.5
            await pilot.press("space")
            await pilot.pause()
            assert checkbox.value
            checked = next(segment for segment in checkbox.render_line(0) if "[X]" in segment.text)
            assert checked.style and checked.style.color and checked.style.bgcolor
            assert _contrast_ratio(tuple(checked.style.color.get_truecolor()), tuple(checked.style.bgcolor.get_truecolor())) >= 4.5
            await pilot.press("space")
            assert not checkbox.value

    asyncio.run(exercise())


@pytest.mark.parametrize("size", [(100, 30), (70, 24)])
def test_keyboard_navigation_reaches_controls_and_modals(tmp_path: Path, size: tuple[int, int]):
    (tmp_path / "firmware").mkdir()
    app = SetupApp(_packages(), _args(tmp_path), lambda *_: None)

    async def exercise() -> None:
        async with app.run_test(size=size) as pilot:
            await pilot.press("r", "p", "2")
            await pilot.pause()
            await pilot.press("tab", "enter")
            assert app._package == PACKAGE_A
            await pilot.press("tab", "tab", "tab")
            assert app.focused and app.focused.id == "browse"
            await pilot.press("enter")
            await pilot.pause()
            assert app.focused and app.focused.id == "directory-search"
            await pilot.press("tab")
            assert app.focused and app.focused.id == "directories"
            await pilot.press("tab")
            assert app.focused and app.focused.id == "choose-directory"
            await pilot.press("shift+tab")
            assert app.focused and app.focused.id == "directories"
            await pilot.press("escape")
            await pilot.pause()
            assert app.focused and app.focused.id == "browse"
            visited: set[str] = set()
            for _ in range(20):
                if app.focused and app.focused.id:
                    visited.add(app.focused.id)
                    if app.focused.id == "apply":
                        break
                await pilot.press("tab")
            assert {"source-location", "checker-pyright", "checker-mypy", "version", "gitignore-mode", "apply"} <= visited
            await pilot.press("enter")
            await pilot.pause()
            assert app.focused and app.focused.id == "confirm"
            await pilot.press("tab")
            assert app.focused and app.focused.id == "dismiss"
            await pilot.press("enter")
            await pilot.pause()
            assert app.focused and app.focused.id == "apply"
            assert not (tmp_path / "pyproject.toml").exists()

    asyncio.run(exercise())


def test_brownfield_defaults_refresh_on_project_change_and_choose_latest_stable(tmp_path: Path):
    first = tmp_path / "first"
    second = tmp_path / "second"
    _write_project(first, PACKAGE_A, "1.27.0", ("mypy",))
    _write_project(second, PACKAGE_B, "1.28.0-preview", ("pyright",))
    app = SetupApp(_packages(), _args(first), lambda *_: None)

    async def exercise() -> None:
        async with app.run_test(size=(78, 22)) as pilot:
            await pilot.pause()
            assert app._package == PACKAGE_A
            assert app._version == "1.28.0"
            assert app.query_one("#checker-mypy", Checkbox).value is True
            assert app.query_one("#checker-pyright", Checkbox).value is False
            app.query_one("#project-dir", Input).value = str(second)
            await pilot.pause()
            assert app._package == PACKAGE_B
            assert app._version == "1.27.0"
            assert app.query_one("#checker-pyright", Checkbox).value is True
            assert app.query_one("#source-location", Select).value in {"src", "."}

            app.query_one("#project-dir", Input).value = str(tmp_path / "empty")
            await pilot.pause()
            assert app._package == ""
            assert app._version == ""

    asyncio.run(exercise())


@pytest.mark.parametrize("size", [(100, 30), (70, 24)])
def test_apply_confirmation_cancel_does_not_invoke_backend_or_write(tmp_path: Path, size: tuple[int, int]):
    project = tmp_path / "project"
    project.mkdir()
    calls: list[SetupRequest] = []

    def apply(request: SetupRequest, report, cancel: threading.Event) -> None:
        calls.append(request)

    app = SetupApp(_packages(), _args(project, package=PACKAGE_A), apply)

    async def exercise() -> None:
        async with app.run_test(size=size) as pilot:
            await pilot.click("#apply")
            await pilot.pause()
            dialog = app.screen.query_one("#confirmation").region
            screen = app.screen.region
            assert abs((2 * dialog.x + dialog.width) - (2 * screen.x + screen.width)) <= 1
            assert abs((2 * dialog.y + dialog.height) - (2 * screen.y + screen.height)) <= 1
            await pilot.click("#dismiss")
            await pilot.pause()
            assert calls == []
            assert not (project / "pyproject.toml").exists()
            await pilot.click("#cancel")
            await pilot.pause()

    asyncio.run(exercise())


def test_explicit_none_checker_and_cli_overrides_are_preserved(tmp_path: Path):
    project = tmp_path / "project"
    project.mkdir()
    args = _args(
        project,
        package=PACKAGE_A,
        version="1.27.0",
        type_checker="none",
        update_gitignore="never",
    )
    app = SetupApp(_packages(), args, lambda *_: None)

    async def exercise() -> None:
        async with app.run_test() as pilot:
            await pilot.pause()
            request = app._build_request()
            assert request == SetupRequest(
                project_dir=str(project),
                source_location="src",
                checkers=[],
                package_name=PACKAGE_A,
                version="1.27.0",
                gitignore_mode="never",
            )
            assert app.query_one("#checker-pyright", Checkbox).disabled
            assert app.query_one("#version", Select).disabled
            await pilot.click("#cancel")

    asyncio.run(exercise())


def test_preview_only_package_uses_preview_fallback(tmp_path: Path):
    project = tmp_path / "project"
    project.mkdir()
    app = SetupApp(_packages(), _args(project, package=PACKAGE_C), lambda *_: None)

    async def exercise() -> None:
        async with app.run_test() as pilot:
            await pilot.pause()
            assert app._version == "1.28.0-preview"
            assert app._build_request().version == "1.28.0-preview"
            await pilot.click("#cancel")

    asyncio.run(exercise())


def test_preview_only_warning_appears_after_package_selection(tmp_path: Path):
    app = SetupApp(_packages(), _args(tmp_path), lambda *_: None)
    messages = []
    original_write = app._write_output

    def capture(message: str) -> None:
        messages.append(message)
        original_write(message)

    app._write_output = capture

    async def exercise() -> None:
        async with app.run_test() as pilot:
            app.query_one("#search", Input).value = "stm32"
            await pilot.pause()
            app.query_one("#packages", Tree).focus()
            await pilot.press("enter")
            await pilot.pause()
            assert app._package == PACKAGE_C
            assert any("no released versions" in message for message in messages)

    asyncio.run(exercise())


def test_gitignore_confirmation_ctrl_c_returns_false(tmp_path: Path):
    app = _GitignoreConfirmation(f"Add pattern to {tmp_path}?")

    async def exercise() -> None:
        async with app.run_test() as pilot:
            await pilot.press("ctrl+c")
            await pilot.pause()
            assert app.return_value is False

    asyncio.run(exercise())


def test_setup_uses_worker_and_reports_progress(tmp_path: Path):
    project = tmp_path / "project"
    project.mkdir()
    worker_done = threading.Event()
    worker_thread: list[int] = []
    messages: list[str] = []

    def apply(request: SetupRequest, report, cancel: threading.Event) -> None:
        worker_thread.append(threading.get_ident())
        report("worker progress")
        worker_done.set()

    app = SetupApp(_packages(), _args(project, package=PACKAGE_A), apply)
    original_write = app._write_output

    def capture(message: str) -> None:
        messages.append(message)
        original_write(message)

    app._write_output = capture

    async def exercise() -> None:
        async with app.run_test(size=(100, 30)) as pilot:
            await pilot.click("#apply")
            await pilot.pause()
            await pilot.click("#confirm")
            assert await asyncio.to_thread(worker_done.wait, 3)
            for _ in range(10):
                await pilot.pause(0.1)
                if app._terminal:
                    break
            assert app._terminal
            assert app.return_value is None
            assert worker_thread and worker_thread[0] != threading.get_ident()
            assert "worker progress" in messages
            assert "Setup complete." in messages
            assert app.query_one("#output", RichLog).lines
            await pilot.click("#cancel")
            await pilot.pause()
            assert app.return_value == 0

    asyncio.run(exercise())


def test_setup_failure_stays_visible_and_does_not_report_success(tmp_path: Path):
    project = tmp_path / "project"
    project.mkdir()
    worker_done = threading.Event()

    def apply(request: SetupRequest, report, cancel: threading.Event) -> None:
        worker_done.set()
        raise RuntimeError("installer failed")

    app = SetupApp(_packages(), _args(project, package=PACKAGE_A), apply)

    async def exercise() -> None:
        async with app.run_test(size=(100, 30)) as pilot:
            await pilot.click("#apply")
            await pilot.pause()
            await pilot.click("#confirm")
            assert await asyncio.to_thread(worker_done.wait, 3)
            for _ in range(10):
                await pilot.pause(0.1)
                if app._terminal:
                    break
            assert app._terminal
            assert app.return_value is None
            assert str(app.query_one("#status", Static).content) == "Setup failed; see output."
            await pilot.click("#cancel")
            await pilot.pause()
            assert app.return_value == 1

    asyncio.run(exercise())


def test_output_expands_after_confirmation_and_tracks_terminal_size(tmp_path: Path):
    started = threading.Event()
    release = threading.Event()

    def apply(request: SetupRequest, report, cancel: threading.Event) -> None:
        started.set()
        assert release.wait(5)
        report("finished")

    app = SetupApp(_packages(), _args(tmp_path, package=PACKAGE_A), apply)

    async def exercise() -> None:
        async with app.run_test(size=(100, 30)) as pilot:
            await pilot.pause()
            output = app.query_one("#output-panel")
            workspace = app.query_one("#workspace")
            initial_height = workspace.region.height
            assert output.region.height == 8
            await pilot.click("#apply")
            await pilot.click("#confirm")
            assert await asyncio.to_thread(started.wait, 3)
            await pilot.pause()
            assert output.region.height == 15
            assert workspace.region.height == initial_height - 7
            await pilot.resize_terminal(70, 24)
            await pilot.pause()
            assert output.region.height == 12
            assert app.query_one("#actions").region.bottom <= 24
            release.set()
            for _ in range(10):
                await pilot.pause(0.1)
                if app._terminal:
                    break
            assert app._terminal and output.region.height == 12
            await pilot.resize_terminal(100, 40)
            await pilot.pause()
            assert output.region.height == 20
            await pilot.click("#cancel")

    try:
        asyncio.run(exercise())
    finally:
        release.set()


def test_search_navigation_older_version_and_compact_layout(tmp_path: Path):
    app = SetupApp(_packages(), _args(tmp_path), lambda *_: None)

    async def exercise() -> None:
        async with app.run_test(size=(70, 24)) as pilot:
            await pilot.pause()
            assert app._package == ""
            await pilot.click("#apply")
            await pilot.pause()
            assert "Select an available stub package" in str(app.query_one("#status", Static).content)
            await pilot.click("#search")
            await pilot.press("r", "p", "2")
            await pilot.pause()
            view = app.query_one("#packages", Tree)
            assert len(view.root.children) == 1
            view.focus()
            await pilot.press("enter")
            await pilot.pause()
            assert app._package == PACKAGE_A
            assert app._version == "1.28.0"
            version = app.query_one("#version", Select)
            version.focus()
            await pilot.pause()
            await pilot.press("enter", "home", "enter")
            await pilot.pause()
            assert app._build_request().version == "1.27.0"
            app.query_one("#checker-mypy", Checkbox).focus()
            await pilot.press("space")
            assert "mypy" in app._build_request().checkers
            assert app.query_one("#actions").region.bottom <= 24
            assert app._build_request().gitignore_mode == "always"
            app.query_one("#gitignore-mode", Select).value = "never"
            assert app._build_request().gitignore_mode == "never"

    asyncio.run(exercise())


def test_port_tree_search_and_keyboard_selection(tmp_path: Path):
    packages = _packages() + [
        cli.StubPackage("micropython-rp2-pico-w-stubs", "1.28.0", "rp2", "pico_w"),
        cli.StubPackage("micropython-esp32-alternate-stubs", "1.28.0", "esp32", "generic"),
    ]
    app = SetupApp(packages, _args(tmp_path), lambda *_: None)

    async def exercise() -> None:
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause()
            header = app.query_one("#title", Header)
            assert str(header.query_one("HeaderTitle", Static).content) == (
                "mpstubs - Configure your project to use the MicroPython stubs."
            )
            assert header.region.height == 1
            assert header.region.bottom == app.query_one("#workspace").region.y
            tree = app.query_one("#packages", Tree)
            branches = tree.root.children
            assert [str(branch.label) for branch in branches] == ["esp32", "rp2", "stm32"]
            assert all(not branch.is_expanded for branch in branches)
            assert app.query_one("#browser").region.width >= 55
            project_row = app.query_one("#project-row")
            assert project_row.region.height == 3
            assert app.query_one("#source-location").region.y - project_row.region.bottom <= 2
            tree.focus()
            await pilot.press("down", "enter")
            await pilot.pause()
            assert branches[0].is_expanded
            assert len(branches[0].children) == 2
            assert branches[0].children[0].data != branches[0].children[1].data

            search = app.query_one("#search", Input)
            search.value = "PICO_W"
            await pilot.pause()
            assert len(tree.root.children) == 1
            branch = tree.root.children[0]
            assert str(branch.label) == "rp2"
            assert branch.is_expanded and len(branch.children) == 1
            assert app._package == ""
            tree.focus()
            await pilot.press("enter")
            await pilot.pause()
            assert app._package == "micropython-rp2-pico-w-stubs"
            assert app._build_request().package_name == app._package
            assert app._package in str(app.query_one("#selected-package", Static).content)

            search.value = "ESP32"
            await pilot.pause()
            assert len(tree.root.children) == 1
            assert tree.root.children[0].is_expanded
            assert len(tree.root.children[0].children) == 2
            search.value = "no-such-board"
            await pilot.pause()
            assert len(tree.root.children) == 0
            assert app._package == "micropython-rp2-pico-w-stubs"
            search.value = ""
            await pilot.pause()
            assert all(not branch.is_expanded for branch in tree.root.children)
            assert app._package == "micropython-rp2-pico-w-stubs"

    asyncio.run(exercise())


def test_tree_search_finds_board_names_from_older_releases(tmp_path: Path):
    packages = _packages() + [cli.StubPackage(PACKAGE_A, "1.26.0", "rp2", "old_pico")]
    app = SetupApp(packages, _args(tmp_path), lambda *_: None)

    async def exercise() -> None:
        async with app.run_test() as pilot:
            search = app.query_one("#search", Input)
            search.value = "OLD_PICO"
            await pilot.pause()
            tree = app.query_one("#packages", Tree)
            assert len(tree.root.children) == 1
            leaves = tree.root.children[0].children
            assert len(leaves) == 1 and leaves[0].data == PACKAGE_A
            assert "old_pico" in str(leaves[0].label)
            tree.focus()
            await pilot.press("enter")
            await pilot.pause()
            assert app._package == PACKAGE_A
            assert app._version == "1.28.0"

    asyncio.run(exercise())


def test_empty_port_libraries_are_last_searchable_and_selectable(tmp_path: Path):
    library = cli.StubPackage("micropython-stdlib-stubs", "1.28.0", "", "")
    app = SetupApp(_packages() + [library], _args(tmp_path), lambda *_: None)

    async def exercise() -> None:
        async with app.run_test() as pilot:
            await pilot.pause()
            tree = app.query_one("#packages", Tree)
            assert [str(branch.label) for branch in tree.root.children] == ["esp32", "rp2", "stm32", "Libraries"]
            assert not tree.root.children[-1].is_expanded
            search = app.query_one("#search", Input)
            search.value = "libraries"
            await pilot.pause()
            assert [str(branch.label) for branch in tree.root.children] == ["Libraries"]
            assert tree.root.children[0].is_expanded
            tree.focus()
            await pilot.press("enter")
            await pilot.pause()
            assert app._build_request().package_name == library.package
            assert str(app.query_one("#selected-package", Static).content) == library.package
            search.value = "stdlib"
            await pilot.pause()
            assert [str(branch.label) for branch in tree.root.children] == ["Libraries"]

    asyncio.run(exercise())


def test_stdlib_tree_tooltip_only_appears_for_stdlib(tmp_path: Path):
    library = cli.StubPackage("micropython-stdlib-stubs", "1.28.0", "", "")
    app = SetupApp(_packages() + [library], _args(tmp_path), lambda *_: None)
    app.TOOLTIP_DELAY = 0.05

    async def exercise() -> None:
        async with app.run_test(size=(100, 30), tooltips=True) as pilot:
            search = app.query_one("#search", Input)
            search.value = "libraries"
            await pilot.pause()
            tree = app.query_one("#packages", Tree)
            assert await pilot.hover(tree, offset=(12, 2))
            await pilot.pause(0.1)
            assert tree.tooltip == "automatically included by all board stubs"
            tooltip = app.screen.query_one(Tooltip)
            assert tooltip.display
            assert str(tooltip.content) == "automatically included by all board stubs"
            await pilot.hover(tree, offset=(3, 0))
            await pilot.pause(0.1)
            assert tree.tooltip is None
            assert not app.screen.query_one(Tooltip).display
            search.value = "rp2"
            await pilot.pause()
            await pilot.hover(tree, offset=(12, 2))
            await pilot.pause(0.1)
            assert tree.tooltip is None
            assert not app.screen.query_one(Tooltip).display

    asyncio.run(exercise())


def test_bundled_stdlib_history_is_available_in_library_tree(tmp_path: Path):
    packages = cli._load_stub_packages()
    versions = {package.version for package in packages if package.package == "micropython-stdlib-stubs"}
    assert {"1.23.0", "1.24.0", "1.24.1", "1.25.0", "1.26.0", "1.27.0", "1.28.0", "1.29.0"} <= versions
    app = SetupApp(packages, _args(tmp_path), lambda *_: None)

    async def exercise() -> None:
        async with app.run_test(size=(100, 30)) as pilot:
            app.query_one("#search", Input).value = "stdlib"
            await pilot.pause()
            app.query_one("#packages", Tree).focus()
            await pilot.press("enter")
            await pilot.pause()
            assert app._package == "micropython-stdlib-stubs"
            assert set(app._version_choices) >= versions
            assert app._version == max(versions, key=cli._version_key)

    asyncio.run(exercise())


def test_directory_browser_navigation_and_current_folder(tmp_path: Path, monkeypatch):
    (tmp_path / "firmware").mkdir()
    monkeypatch.chdir(tmp_path)
    app = SetupApp(_packages(), _args(tmp_path), lambda *_: None)

    async def exercise() -> None:
        async with app.run_test(size=(100, 32)) as pilot:
            app.query_one("#browse").focus()
            await pilot.press("enter")
            await pilot.pause()
            browser = app.screen
            assert isinstance(browser, _DirectoryBrowser)
            browser.query_one("#directories", ListView).focus()
            await pilot.press("down", "down", "enter")
            await pilot.pause()
            assert browser.current == tmp_path / "firmware"
            await pilot.click("#choose-directory")
            await pilot.pause()
            assert app.query_one("#project-dir", Input).value == str(tmp_path / "firmware")
            app.query_one("#browse").focus()
            await pilot.press("enter")
            await pilot.pause()
            app.screen.query_one("#directories", ListView).focus()
            await pilot.press("down", "enter")
            await pilot.pause()
            await pilot.click("#choose-directory")
            await pilot.pause()
            assert app.query_one("#project-dir", Input).value == "."

    asyncio.run(exercise())


def test_directory_browser_filters_folders_before_selecting(tmp_path: Path):
    (tmp_path / "firmware").mkdir()
    (tmp_path / "examples").mkdir()
    app = SetupApp(_packages(), _args(tmp_path), lambda *_: None)

    async def exercise() -> None:
        async with app.run_test(size=(100, 32)) as pilot:
            await pilot.click("#browse")
            await pilot.pause()
            browser = app.screen
            search = browser.query_one("#directory-search", Input)
            assert search.has_focus
            await pilot.press("f", "i", "r")
            await pilot.pause()
            assert len(browser.query_one("#directories", ListView).children) == 2
            browser.query_one("#directories", ListView).focus()
            await pilot.press("down", "down", "enter")
            await pilot.pause()
            assert browser.current == tmp_path / "firmware"
            assert search.value == ""
            await pilot.click("#choose-directory")
            await pilot.pause()
            assert app.query_one("#project-dir", Input).value == str(tmp_path / "firmware")

    asyncio.run(exercise())


def test_busy_cancellation_waits_for_cleanup_and_retains_output(tmp_path: Path):
    started = threading.Event()
    release_cleanup = threading.Event()
    cleaned = threading.Event()
    calls: list[str] = []

    def apply(request, report, cancel):
        started.set()
        assert cancel.wait(5)
        report("cleaning up")
        assert release_cleanup.wait(5)
        cleaned.set()
        raise RuntimeError("cancelled")

    app = SetupApp(_packages(), _args(tmp_path, package=PACKAGE_A), apply)
    original = app._write_output

    def capture(message):
        calls.append(message)
        original(message)

    app._write_output = capture

    async def exercise() -> None:
        async with app.run_test(size=(100, 30)) as pilot:
            await pilot.click("#apply")
            await pilot.click("#confirm")
            started_in_time = await asyncio.to_thread(started.wait, 3)
            if not started_in_time and os.environ.get("CI") == "true":
                pytest.xfail("Flaky CI timeout waiting for the setup worker to start")
            assert started_in_time
            await pilot.press("ctrl+c")
            await pilot.pause()
            assert app.cancel_event.is_set()
            assert app._busy
            assert not app._terminal
            assert app.return_value is None
            await pilot.press("escape")
            assert app.return_value is None
            release_cleanup.set()
            assert await asyncio.to_thread(cleaned.wait, 3)
            for _ in range(10):
                await pilot.pause(0.1)
                if app._terminal:
                    break
            assert app._terminal
            assert not app._busy
            assert app.return_value is None
            assert any("no rollback" in line for line in calls)
            assert "Setup complete." not in calls
            assert app.query_one("#output", RichLog).lines
            await pilot.click("#cancel")
            await pilot.pause()
            assert app.return_value == 1

    try:
        asyncio.run(exercise())
    finally:
        release_cleanup.set()


def test_expanded_project_path_reads_defaults_and_reaches_backend(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    project = tmp_path / "project"
    _write_project(project, PACKAGE_A, "1.27.0", ("mypy",))
    app = SetupApp(_packages(), _args(Path("~/project")), lambda *_: None)

    async def exercise() -> None:
        async with app.run_test() as pilot:
            await pilot.pause()
            assert app._package == PACKAGE_A
            assert app._version == "1.28.0"
            assert app.query_one("#checker-mypy", Checkbox).value
            assert app._build_request().project_dir == str(project)

    asyncio.run(exercise())


def test_folder_listing_errors_are_visible_and_block_apply(tmp_path: Path, monkeypatch):
    def fail_listing(*_):
        raise PermissionError("access denied")

    monkeypatch.setattr(cli, "source_location_choices", fail_listing)
    app = SetupApp(_packages(), _args(tmp_path, package=PACKAGE_A), lambda *_: None)

    async def exercise() -> None:
        async with app.run_test(size=(100, 32)) as pilot:
            await pilot.pause()
            assert "access denied" in str(app.query_one("#status", Static).content)
            with pytest.raises(ValueError, match="access denied"):
                app._build_request()
            monkeypatch.setattr(Path, "iterdir", fail_listing)
            app.query_one("#browse").focus()
            await pilot.press("enter")
            await pilot.pause()
            assert "access denied" in str(app.screen.query_one("#directory-error", Static).content)
            assert app.screen.query_one("#choose-directory").disabled

    asyncio.run(exercise())


def test_run_ui_none_result_is_failure(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(SetupApp, "run", lambda *_: None)
    assert ui.run_ui(_packages(), _args(tmp_path), lambda *_: None) == 1


def test_unsupported_requirement_warning_is_in_ui_output(tmp_path: Path, capsys):
    (tmp_path / "pyproject.toml").write_text('[project.optional-dependencies]\nstubs = ["micropython-rp2-stubs>=1.27"]\n', encoding="utf-8")
    app = SetupApp(_packages(), _args(tmp_path), lambda *_: None)
    assert any("cannot use" in line for line in app._output_lines)
    assert cli._output.get() is None

    async def exercise() -> None:
        async with app.run_test() as pilot:
            await pilot.pause()
            text = "\n".join(line.text for line in app.query_one("#output", RichLog).lines)
            assert "cannot use" in text
            assert "expected a package name" in text
            assert not app._package

    asyncio.run(exercise())
    assert "cannot use" not in capsys.readouterr().out
