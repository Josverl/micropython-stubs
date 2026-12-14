from __future__ import annotations

import os
import shutil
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


@pytest.mark.parametrize(
    "state,flags,expected",
    [
        ("missing", [], True),
        ("empty", [], True),
        ("existing", [], False),
        ("missing", ["--no-scaffold"], False),
        ("existing", ["--scaffold"], True),
    ],
)
def test_cli_scaffold_defaults_and_overrides(monkeypatch, capsys, tmp_path: Path, state: str, flags: list[str], expected: bool):
    project = tmp_path / "project"
    if state != "missing":
        project.mkdir()
    if state == "existing":
        (project / "existing.txt").write_text("keep", encoding="utf-8")
    package = cli.StubPackage("micropython-rp2-stubs", "1.28.0", "rp2", "GENERIC")
    monkeypatch.setattr(cli, "_load_stub_packages", lambda: [package])
    monkeypatch.setattr(cli, "install_stubs", lambda pkg, target: None)
    assert cli.main([str(project), "--package", package.package, "--type-checker", "none", "--update-gitignore", "never", *flags]) == 0
    assert (project / "src").is_dir()
    assert (project / "src" / "lib").exists() is expected
    assert (project / "src" / "main.py").exists() is expected
    script = "runme.ps1" if sys.platform == "win32" else "runme.sh"
    other = "runme.sh" if sys.platform == "win32" else "runme.ps1"
    assert (project / script).exists() is expected
    assert not (project / other).exists()
    assert f"Successfully configured {project} for {package.package}." in capsys.readouterr().out


def test_scaffold_preserves_files_and_rejects_directory_conflicts(tmp_path: Path):
    source = tmp_path / "src"
    source.mkdir()
    paths = [source / "main.py", tmp_path / "runme.sh", tmp_path / "runme.ps1"]
    for path in paths:
        path.write_text(f"existing {path.name}", encoding="utf-8")
    cli.create_scaffold(tmp_path, "src")
    cli.create_scaffold(tmp_path, "src")
    assert (source / "lib").is_dir()
    assert [path.read_text(encoding="utf-8") for path in paths] == [f"existing {path.name}" for path in paths]
    selected_script = paths[2] if sys.platform == "win32" else paths[1]
    selected_script.unlink()
    selected_script.mkdir()
    with pytest.raises(ValueError, match="path is a directory"):
        cli.create_scaffold(tmp_path, "src")


@pytest.mark.parametrize("platform,script,other", [("linux", "runme.sh", "runme.ps1"), ("win32", "runme.ps1", "runme.sh")])
def test_scaffold_generates_only_host_script(monkeypatch, tmp_path: Path, platform: str, script: str, other: str):
    with monkeypatch.context() as context:
        context.setattr(cli.sys, "platform", platform)
        cli.create_scaffold(tmp_path, "src")
    assert (tmp_path / script).is_file()
    assert not (tmp_path / other).exists()


@pytest.mark.parametrize("platform,script", [("linux", "runme.sh"), ("win32", "runme.ps1")])
def test_scaffold_reads_and_substitutes_packaged_templates(monkeypatch, tmp_path: Path, platform: str, script: str):
    resources = tmp_path / "resources"
    templates = resources / "scaffold"
    shutil.copytree(Path(cli.__file__).parent / "scaffold", templates)
    with (templates / "main.py").open("a", encoding="utf-8") as file:
        file.write("# {{src_folder}}\n")
    with (templates / script).open("a", encoding="utf-8") as file:
        file.write("\n# {{src_folder}}\n# updated template\n")
    project = tmp_path / "project"
    project.mkdir()
    with monkeypatch.context() as context:
        context.setattr(cli.sys, "platform", platform)
        context.setattr(cli, "files", lambda _: resources)
        cli.create_scaffold(project, "custom source")
    assert (project / "custom source" / "main.py").read_text(encoding="utf-8").endswith("# custom source\n")
    script_content = (project / script).read_text(encoding="utf-8")
    assert "custom source" in script_content
    assert "{{src_folder}}" not in script_content
    assert script_content.endswith("# updated template\n")


def test_missing_scaffold_template_fails_without_creating_empty_file(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(cli, "files", lambda _: tmp_path / "missing")
    with pytest.raises(FileNotFoundError):
        cli.create_scaffold(tmp_path, "src")
    assert not (tmp_path / "src" / "main.py").exists()


def test_scaffold_in_project_root_and_invalid_project_path(tmp_path: Path):
    cli.create_scaffold(tmp_path, ".")
    assert (tmp_path / "lib").is_dir()
    template = (Path(cli.__file__).parent / "scaffold" / "main.py").read_text(encoding="utf-8")
    assert (tmp_path / "main.py").read_text(encoding="utf-8") == template.replace("{{src_folder}}", ".")
    with pytest.raises(ValueError, match="not a directory"):
        cli.scaffold_default(tmp_path / "main.py")


@pytest.mark.skipif(os.name == "nt", reason="Uses a POSIX fake mpremote executable")
@pytest.mark.parametrize("kind", ["sh", "ps1"])
@pytest.mark.parametrize("source_name", ["source 'quoted'", "source $(printf injected)"])
def test_scaffold_scripts_use_selected_source_and_propagate_failure(monkeypatch, tmp_path: Path, kind: str, source_name: str):
    if kind == "ps1" and not shutil.which("pwsh"):
        pytest.skip("PowerShell is not installed")
    project = tmp_path / "project with spaces"
    project.mkdir()
    resources = tmp_path / "resources"
    templates = resources / "scaffold"
    templates.mkdir(parents=True)
    (templates / "main.py").write_text("# test scaffold\n", encoding="utf-8")
    (templates / "runme.sh").write_text(
        '#!/bin/sh\nset -eu\ncd "$(dirname "$0")"\nexec mpremote mount {{src_folder}} run {{src_folder}}/main.py\n',
        encoding="utf-8",
    )
    (templates / "runme.ps1").write_text(
        "$ErrorActionPreference = 'Stop'\n"
        "$source = Join-Path $PSScriptRoot '{{src_folder}}'\n"
        "& mpremote mount $source run (Join-Path $source 'main.py')\n"
        "exit $LASTEXITCODE\n",
        encoding="utf-8",
    )
    with monkeypatch.context() as context:
        context.setattr(cli.sys, "platform", "win32" if kind == "ps1" else "linux")
        context.setattr(cli, "files", lambda _: resources)
        cli.create_scaffold(project, source_name)
    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    fake = fake_bin / "mpremote"
    fake.write_text(
        '#!/bin/sh\npwd > "$MPSTUBS_TEST_CWD"\nprintf "%s\\n" "$@" > "$MPSTUBS_TEST_ARGS"\nexit "${MPSTUBS_TEST_EXIT:-0}"\n',
        encoding="utf-8",
    )
    fake.chmod(0o755)
    args_file = tmp_path / "args.txt"
    cwd_file = tmp_path / "cwd.txt"
    env = {
        **os.environ,
        "PATH": f"{fake_bin}{os.pathsep}{os.environ.get('PATH', '')}",
        "MPSTUBS_TEST_ARGS": str(args_file),
        "MPSTUBS_TEST_CWD": str(cwd_file),
        "MPSTUBS_TEST_EXIT": "7",
    }
    script = project / f"runme.{kind}"
    command = [str(script)] if kind == "sh" else ["pwsh", "-NoProfile", "-NonInteractive", "-File", str(script)]
    result = subprocess.run(command, cwd=tmp_path, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True)
    assert result.returncode == 7, result.stderr
    mounted_source = source_name if kind == "sh" else str(project / source_name)
    assert args_file.read_text(encoding="utf-8").splitlines() == [
        "mount",
        mounted_source,
        "run",
        f"{mounted_source}/main.py",
    ]
    assert cwd_file.read_text(encoding="utf-8").strip() == str(project if kind == "sh" else tmp_path)
    env["MPSTUBS_TEST_EXIT"] = "0"
    success = subprocess.run(command, cwd=tmp_path, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True)
    assert success.returncode == 0, success.stderr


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
            SetupRequest(str(tmp_path), "src", ["pyright", "mypy"], package.package, package.version, "never", True),
            output.append,
            threading.Event(),
        )
        return 0

    monkeypatch.setattr(cli, "install_stubs", install)
    monkeypatch.setattr(ui, "run_ui", run)
    assert cli.main([str(tmp_path)]) == 0
    config = tomllib.loads((tmp_path / "pyproject.toml").read_text(encoding="utf-8"))
    assert {"pyright", "mypy"}.issubset(config["tool"])
    assert config["project"]["optional-dependencies"]["stubs"] == ["micropython-rp2-stubs==1.28.0.*"]
    assert installed == [(package.package, tmp_path / "typings", False)]
    assert (tmp_path / "src" / "lib").is_dir()
    assert (tmp_path / "src" / "main.py").is_file()
    script = "runme.ps1" if sys.platform == "win32" else "runme.sh"
    assert (tmp_path / script).is_file()
    assert any(f"Successfully configured {tmp_path} for {package.package}." in line for line in output)


def test_positional_project_path_opens_interactive_setup(monkeypatch, tmp_path: Path):
    from mpstubs import ui

    project = tmp_path / "my project"
    project.mkdir()
    monkeypatch.setattr(cli, "_load_stub_packages", lambda: [])
    monkeypatch.setattr(cli.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(cli.sys.stdout, "isatty", lambda: True)
    paths = []
    monkeypatch.setattr(ui, "run_ui", lambda packages, args, apply: paths.append(args.project_dir) or 0)
    assert cli.main([str(project)]) == 0
    assert paths == [str(project)]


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
