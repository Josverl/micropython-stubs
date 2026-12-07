from __future__ import annotations

import subprocess
import sys
import threading
from pathlib import Path

import pytest

from mpstubs import cli
from mpstubs.ui import SetupRequest

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib


@pytest.mark.parametrize("force", [False, True])
def test_apply_setup_preserves_brownfield_and_handles_multiple_checkers(monkeypatch, tmp_path: Path, force: bool):
    config_path = tmp_path / "pyproject.toml"
    config_path.write_text(
        '[project]\nname = "firmware"\nversion = "1.0"\n'
        '[project.optional-dependencies]\ndev = ["pytest"]\n'
        '[tool.pyright]\ntypeCheckingMode = "basic"\n'
        "[tool.other]\nvalue = 42\n",
        encoding="utf-8",
    )
    package = cli.StubPackage("micropython-rp2-stubs", "1.28.0", "rp2", "GENERIC")
    install_calls = []

    def install(pkg, target, *, cancel_event):
        install_calls.append((pkg.package, target))
        target.mkdir()
        (target / "time.pyi").write_text("# time\n", encoding="utf-8")

    monkeypatch.setattr(cli, "install_stubs", install)
    monkeypatch.setattr(cli.time, "sleep", lambda _: None)
    cancel_event = threading.Event()
    monkeypatch.setattr(cancel_event, "wait", lambda timeout: False)
    cli.apply_setup(
        packages=[package],
        package_name=package.package,
        version=package.version,
        project_dir=str(tmp_path),
        source_location="src",
        target_name="typings",
        type_checkers=["pyright", "mypy", "ty", "ruff"],
        gitignore_mode="never",
        force=force,
        cancel_event=cancel_event,
    )
    config = tomllib.loads(config_path.read_text(encoding="utf-8"))
    assert {"pyright", "mypy", "ty", "ruff", "other"} == set(config["tool"])
    assert config["tool"]["pyright"]["typeCheckingMode"] == ("standard" if force else "basic")
    assert config["tool"]["other"] == {"value": 42}
    assert config["project"]["optional-dependencies"] == {
        "dev": ["pytest"],
        "stubs": ["micropython-rp2-stubs==1.28.0.*"],
    }
    assert (tmp_path / "typings-stdlib" / "stdlib" / "time.pyi").exists()
    assert install_calls == [(package.package, tmp_path / "typings")]


def test_apply_setup_rejects_bad_checker_before_changes(tmp_path: Path):
    package = cli.StubPackage("micropython-rp2-stubs", "1.28.0", "rp2", "GENERIC")
    with pytest.raises(ValueError, match="missing-checker"):
        cli.apply_setup(
            packages=[package],
            package_name=package.package,
            version=package.version,
            project_dir=str(tmp_path),
            source_location="src",
            target_name="typings",
            type_checkers=["pyright", "missing-checker"],
            gitignore_mode="never",
            force=False,
            cancel_event=threading.Event(),
        )
    assert not list(tmp_path.iterdir())


def test_cli_runs_textual_selection_through_shared_backend(monkeypatch, tmp_path: Path):
    from mpstubs import ui

    package = cli.StubPackage("micropython-rp2-stubs", "1.28.0", "rp2", "GENERIC")
    monkeypatch.setattr(cli, "_load_stub_packages", lambda: [package])
    monkeypatch.setattr(cli.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(cli.sys.stdout, "isatty", lambda: True)
    installed = []
    output = []

    def install(pkg, target, *, cancel_event):
        installed.append((pkg.package, target, cancel_event.is_set()))

    def run(packages, args, apply):
        apply(
            SetupRequest(str(tmp_path), "src", ["pyright", "mypy"], package.package, package.version, "never"),
            output.append,
            threading.Event(),
        )
        return 0

    monkeypatch.setattr(cli, "install_stubs", install)
    monkeypatch.setattr(ui, "run_ui", run)
    assert cli.main(["--project-dir", str(tmp_path)]) == 0
    config = tomllib.loads((tmp_path / "pyproject.toml").read_text(encoding="utf-8"))
    assert {"pyright", "mypy"}.issubset(config["tool"])
    assert config["project"]["optional-dependencies"]["stubs"] == ["micropython-rp2-stubs==1.28.0.*"]
    assert installed == [(package.package, tmp_path / "typings", False)]
    assert any("Setup complete." in line for line in output)


def test_tty_gitignore_confirmation_uses_textual(monkeypatch, tmp_path: Path):
    from mpstubs import ui

    monkeypatch.setattr(cli.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(cli.sys.stdout, "isatty", lambda: True)
    calls = []
    monkeypatch.setattr(ui, "confirm_gitignore", lambda project, pattern: calls.append((project, pattern)) or True)
    cli.ensure_gitignore_typings_with_mode(tmp_path, "ask")
    assert calls == [(tmp_path, "typings*")]
    assert (tmp_path / ".gitignore").read_text(encoding="utf-8") == "typings*\n"


def test_cancel_between_setup_steps_prevents_later_changes(monkeypatch, tmp_path: Path):
    package = cli.StubPackage("micropython-rp2-stubs", "1.28.0", "rp2", "GENERIC")
    cancel_event = threading.Event()
    events = []

    def update(*args, **kwargs):
        events.append("update")
        cancel_event.set()

    monkeypatch.setattr(cli, "update_pyproject", update)
    monkeypatch.setattr(cli, "write_optional_dependencies", lambda *args, **kwargs: events.append("dependencies"))
    monkeypatch.setattr(cli, "install_stubs", lambda *args, **kwargs: events.append("install"))
    with pytest.raises(cli.SetupCancelled):
        cli.apply_setup(
            packages=[package],
            package_name=package.package,
            version=package.version,
            project_dir=str(tmp_path),
            source_location="src",
            target_name="typings",
            type_checkers=["pyright", "mypy"],
            gitignore_mode="never",
            force=False,
            cancel_event=cancel_event,
        )
    assert events == ["update"]


def test_streaming_installer_reports_output_and_failure():
    output = []
    token = cli._output.set(output.append)
    try:
        result = cli._run_installer_streaming(
            [sys.executable, "-u", "-c", "import sys; print('started'); print('failed', file=sys.stderr); sys.exit(7)"],
            threading.Event(),
        )
    finally:
        cli._output.reset(token)
    assert result.returncode == 7
    assert "started" in result.stdout and "failed" in result.stderr
    assert "started\n" in output and "failed\n" in output


def test_streaming_installer_reports_output_decoding_errors(monkeypatch):
    real_popen = subprocess.Popen
    monkeypatch.setattr(cli.subprocess, "Popen", lambda *args, **kwargs: real_popen(*args, encoding="utf-8", **kwargs))
    with pytest.raises(RuntimeError, match="Could not read installer stdout"):
        cli._run_installer_streaming(
            [sys.executable, "-c", "import sys; sys.stdout.buffer.write(bytes([255]))"],
            threading.Event(),
        )


def test_streaming_installer_cancellation_reaps_process(monkeypatch):
    started = threading.Event()
    cancelled = threading.Event()
    outcomes = []
    processes = []
    real_popen = subprocess.Popen

    def popen(*args, **kwargs):
        process = real_popen(*args, **kwargs)
        processes.append(process)
        return process

    monkeypatch.setattr(cli.subprocess, "Popen", popen)

    def run():
        token = cli._output.set(lambda line: started.set() if "started" in line else None)
        try:
            cli._run_installer_streaming(
                [sys.executable, "-u", "-c", "import time; print('started', flush=True); time.sleep(30)"], cancelled
            )
        except cli.SetupCancelled:
            outcomes.append("cancelled")
        finally:
            cli._output.reset(token)

    worker = threading.Thread(target=run)
    worker.start()
    try:
        assert started.wait(5)
        cancelled.set()
        worker.join(timeout=10)
        assert not worker.is_alive()
        assert outcomes == ["cancelled"]
        assert len(processes) == 1 and processes[0].poll() is not None
    finally:
        cancelled.set()
        worker.join(timeout=10)


def test_cancelled_metadata_error_does_not_retry_or_clean(monkeypatch, tmp_path: Path):
    package = cli.StubPackage("micropython-rp2-stubs", "1.28.0", "rp2", "GENERIC")
    target = tmp_path / "typings"
    target.mkdir()
    (target / "keep.txt").write_text("keep", encoding="utf-8")
    cancelled = threading.Event()
    calls = []

    def run(cmd, cancel_event):
        calls.append(cmd)
        cancel_event.set()
        return subprocess.CompletedProcess(cmd, 1, "", "Failed to read metadata from installed package")

    monkeypatch.setattr(cli, "_run_installer_streaming", run)
    with pytest.raises(cli.SetupCancelled):
        cli.install_stubs(package, target, cancel_event=cancelled)
    assert len(calls) == 1
    assert (target / "keep.txt").read_text(encoding="utf-8") == "keep"


def test_streaming_metadata_error_cleans_and_retries(monkeypatch, tmp_path: Path):
    package = cli.StubPackage("micropython-rp2-stubs", "1.28.0", "rp2", "GENERIC")
    target = tmp_path / "typings"
    target.mkdir()
    (target / "leftover.txt").write_text("stale", encoding="utf-8")
    calls = []

    def run(cmd, cancel_event):
        calls.append(cmd)
        if len(calls) == 1:
            return subprocess.CompletedProcess(cmd, 1, "", "Failed to read metadata from installed package")
        return subprocess.CompletedProcess(cmd, 0, "installed", "")

    monkeypatch.setattr(cli, "_run_installer_streaming", run)
    cli.install_stubs(package, target, cancel_event=threading.Event())
    assert len(calls) == 2
    assert not (target / "leftover.txt").exists()
