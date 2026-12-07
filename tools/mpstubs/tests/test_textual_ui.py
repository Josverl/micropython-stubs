from __future__ import annotations

import argparse
import asyncio
import threading
from pathlib import Path

import pytest
from textual.widgets import Checkbox, Input, ListView, RichLog, Select, Static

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


def test_apply_confirmation_cancel_does_not_invoke_backend_or_write(tmp_path: Path):
    project = tmp_path / "project"
    project.mkdir()
    calls: list[SetupRequest] = []

    def apply(request: SetupRequest, report, cancel: threading.Event) -> None:
        calls.append(request)

    app = SetupApp(_packages(), _args(project, package=PACKAGE_A), apply)

    async def exercise() -> None:
        async with app.run_test(size=(100, 30)) as pilot:
            await pilot.click("#apply")
            await pilot.pause()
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
            app.query_one("#packages", ListView).focus()
            await pilot.press("down", "enter")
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
            view = app.query_one("#packages", ListView)
            assert len(view.children) == 1
            view.focus()
            await pilot.press("down", "enter")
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
            assert await asyncio.to_thread(started.wait, 3)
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
