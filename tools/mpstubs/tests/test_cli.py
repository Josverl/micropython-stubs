from __future__ import annotations

import importlib.util
import json
import os
import socket
import subprocess
import sys
import threading
import time
from importlib.resources import files
from pathlib import Path
from types import ModuleType

import pytest
from prompt_toolkit.input import create_pipe_input
from prompt_toolkit.output import DummyOutput

pytest.importorskip("mpstubs", reason="Install tools/mpstubs to run the CLI tests")

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib


def _load_setup_script_module():
    installed = importlib.util.find_spec("mpstubs.cli")
    assert installed is not None
    spec = importlib.util.spec_from_file_location("mpstubs.cli_under_test", installed.origin)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    setattr(module, "qprint", lambda *args, **kwargs: None)
    return module


@pytest.mark.parametrize("argv", [["--help"], ["--not-an-option"]])
def test_cli_argument_handling_does_not_access_network(monkeypatch, capsys, argv):
    mod = _load_setup_script_module()

    def unexpected_download(*args, **kwargs):
        pytest.fail("Argument handling must not access the network")

    monkeypatch.setattr(mod, "_load_stub_packages", unexpected_download)
    monkeypatch.setattr(mod, "_load_pyproject_template", unexpected_download)
    with pytest.raises(SystemExit) as exc:
        mod.main(argv)

    assert exc.value.code == (0 if argv == ["--help"] else 2)
    captured = capsys.readouterr()
    assert "usage: mpstubs" in captured.out + captured.err


@pytest.mark.parametrize("entrypoint", [["mpstubs"], [sys.executable, "-m", "mpstubs"]])
def test_installed_entrypoints_work_outside_checkout(entrypoint, tmp_path: Path):
    result = subprocess.run([*entrypoint, "--help"], cwd=tmp_path, capture_output=True, text=True, check=False)

    assert result.returncode == 0, result.stderr
    assert "usage: mpstubs" in result.stdout
    assert "--type-checker" in result.stdout


@pytest.mark.parametrize(
    ("default", "keys", "expected"),
    [
        (".", ["\r"], "."),
        (".", [".", "\r"], "."),
        ("existing-default", ["\r"], "existing-default"),
        (".", ["\t", "\t", "\r", "\r"], "firmware"),
        ("existing-default", ["\t", "\t", "\r", "\r"], "firmware"),
        (".", ["\t", "\t", "\t", "\r", "\r"], "zeta"),
        (".", [f"firmware{os.sep}", "\t", "\r", "\r"], f"firmware{os.sep}nested"),
    ],
)
def test_project_folder_prompt_allows_enter_and_tab(monkeypatch, tmp_path: Path, default, keys, expected):
    mod = _load_setup_script_module()
    monkeypatch.chdir(tmp_path)
    (tmp_path / "firmware").mkdir()
    (tmp_path / "firmware" / "nested").mkdir()
    (tmp_path / "zeta").mkdir()
    real_path = mod.questionary.path

    with create_pipe_input() as pipe:
        monkeypatch.setattr(
            mod.questionary,
            "path",
            lambda *args, **kwargs: real_path(*args, **kwargs, input=pipe, output=DummyOutput()),
        )

        def send_keys():
            for key in keys:
                time.sleep(0.1)
                pipe.send_text(key)

        sender = threading.Thread(target=send_keys, daemon=True)
        sender.start()
        answer = mod.prompt_for_path("Project folder :", default=default, only_directories=True)
        sender.join(timeout=2)
    assert answer == expected


def test_project_folder_prompt_cancel_stops_setup(monkeypatch):
    mod = _load_setup_script_module()
    monkeypatch.setattr(mod.questionary, "path", lambda *args, **kwargs: type("Prompt", (), {"ask": lambda self: None})())

    with pytest.raises(SystemExit, match="Setup cancelled"):
        mod.prompt_for_path("Project folder :", default=".", only_directories=True)


def test_bundled_template_matches_repository_source():
    repo_root = Path(__file__).resolve().parents[3]
    bundled = files("mpstubs").joinpath("data").joinpath("pyproject.toml")
    assert bundled.read_bytes() == (repo_root / "examples/src/pyproject.toml").read_bytes(), "Run tools/mpstubs/refresh_resources.py"


def test_editable_install_reads_repository_metadata():
    mod = _load_setup_script_module()
    repo_root = Path(__file__).resolve().parents[3]
    source = json.loads((repo_root / "data/stub-packages.json").read_text(encoding="utf-8"))
    assert [package.package for package in mod._load_stub_packages()] == [row[0] for row in source["packages"] if len(row) >= 4]


def test_missing_installed_metadata_is_reported(monkeypatch, tmp_path: Path):
    mod = _load_setup_script_module()
    monkeypatch.setattr(mod, "__file__", str(tmp_path / "site-packages" / "mpstubs" / "cli.py"))
    monkeypatch.setattr(mod, "files", lambda package: tmp_path)
    with pytest.raises(FileNotFoundError):
        mod._load_stub_packages()


@pytest.mark.parametrize("source_location", ["src", "application", "."])
def test_bundled_template_supports_all_checkers_and_custom_paths(source_location: str):
    mod = _load_setup_script_module()
    rendered = mod.render_pyproject(mod._load_pyproject_template(), "custom_stubs", source_location)
    tools = tomllib.loads(rendered)["tool"]
    repo_root = Path(__file__).resolve().parents[3]
    quality_tools = tomllib.loads((repo_root / "tests/quality_tests/_configs/pyproject.toml").read_text(encoding="utf-8"))["tool"]
    checkers = mod.available_type_checkers(mod.extract_tool_sections(rendered))
    assert set(checkers) == set(quality_tools)
    assert mod.ordered_type_checker_choices(checkers) == ["pyright", "mypy", "pyrefly", "ruff", "ty", "zuban"]
    library = f"{source_location}/lib"
    assert tools["pyrefly"]["project-includes"] == [f"{source_location}/**/*.py"]
    assert tools["pyrefly"]["search-path"] == [library, "custom_stubs"]
    assert tools["pyrefly"]["typeshed-path"] == "custom_stubs"
    assert "**/custom_stubs/**" in tools["pyrefly"]["project-excludes"]
    assert tools["zuban"]["files"] == [f"{source_location}/*.py"]
    assert tools["zuban"]["mypy_path"] == [library, "custom_stubs", "custom_stubs/stdlib"]
    assert tools["zuban"]["exclude"] == [r"custom_stubs[\/].*"]
    assert tools["ty"]["environment"]["typeshed"] == "./custom_stubs-stdlib"
    assert tools["ruff"]["extend-exclude"] == ["custom_stubs"]


@pytest.mark.parametrize("checker", ["pyrefly", "zuban"])
def test_main_configures_new_checkers_without_network(monkeypatch, tmp_path: Path, checker: str):
    mod = _load_setup_script_module()

    def reject_network(*args, **kwargs):
        pytest.fail("Setup metadata and templates must not require network access")

    monkeypatch.setattr(socket.socket, "connect", reject_network)
    installed = []
    monkeypatch.setattr(mod, "install_stubs", lambda package, target: installed.append((package.package, target)))

    assert (
        mod.main(
            [
                "--project-dir",
                str(tmp_path),
                "--package",
                "micropython-esp32-esp32_generic_c6-stubs",
                "--version",
                "1.28.0.*",
                "--type-checker",
                checker,
                "--target",
                "custom_stubs",
                "--update-gitignore",
                "never",
            ]
        )
        == 0
    )

    config = tomllib.loads((tmp_path / "pyproject.toml").read_text(encoding="utf-8"))
    assert set(config["tool"]) == {checker}
    assert config["project"]["optional-dependencies"]["stubs"] == ["micropython-esp32-esp32_generic_c6-stubs==1.28.0.*"]
    assert installed == [("micropython-esp32-esp32_generic_c6-stubs", tmp_path / "custom_stubs")]


@pytest.mark.parametrize("loader", ["_load_stub_packages", "_load_pyproject_template"])
def test_main_reports_missing_bundled_resources(monkeypatch, capsys, tmp_path: Path, loader: str):
    mod = _load_setup_script_module()

    def missing_resource():
        raise FileNotFoundError("missing package resource")

    monkeypatch.setattr(mod, loader, missing_resource)
    with pytest.raises(SystemExit) as exc:
        mod.main(["--project-dir", str(tmp_path), "--type-checker", "pyrefly"])

    assert exc.value.code == 2
    assert "Could not load bundled" in capsys.readouterr().err
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("version", ["==1.28.0.*", ""])
def test_read_project_stub_requirement_with_comments(tmp_path: Path, version: str):
    mod = _load_setup_script_module()
    (tmp_path / "pyproject.toml").write_text(
        "[project.optional-dependencies]\n"
        "# install to folder typings\n"
        "# uv pip install -r pyproject.toml --extra stubs --target typings\n"
        f'stubs = [\n  "micropython-esp32-esp32_generic_c6-stubs{version}"\n]\n',
        encoding="utf-8",
    )

    assert mod.read_project_stub_requirement(tmp_path) == (
        "micropython-esp32-esp32_generic_c6-stubs",
        "1.28.0.*" if version else None,
    )


@pytest.mark.parametrize(
    "content",
    ['[project]\nname = "firmware"\n', '[project.optional-dependencies]\ndev = ["pytest"]\n'],
)
def test_read_project_without_stub_requirement(tmp_path: Path, content: str):
    mod = _load_setup_script_module()
    assert mod.read_project_stub_requirement(tmp_path) is None
    (tmp_path / "pyproject.toml").write_text(content, encoding="utf-8")
    assert mod.read_project_stub_requirement(tmp_path) is None


@pytest.mark.parametrize(
    ("content", "message"),
    [
        ("[project\n", "Could not read stub defaults"),
        ('[project.optional-dependencies]\nstubs = "micropython-rp2-stubs"\n', "Expected a list of strings"),
    ],
)
def test_read_project_reports_invalid_config(tmp_path: Path, content: str, message: str):
    mod = _load_setup_script_module()
    (tmp_path / "pyproject.toml").write_text(content, encoding="utf-8")

    with pytest.raises(ValueError, match=message):
        mod.read_project_stub_requirement(tmp_path)


@pytest.mark.parametrize(
    "requirements",
    [
        '"micropython-rp2-stubs>=1.28"',
        '"micropython-rp2-stubs==1.28.0.*", "micropython-esp32-stubs==1.28.0.*"',
    ],
)
def test_read_project_warns_when_no_single_default_can_be_used(monkeypatch, tmp_path: Path, requirements: str):
    mod = _load_setup_script_module()
    (tmp_path / "pyproject.toml").write_text(f"[project.optional-dependencies]\nstubs = [{requirements}]\n", encoding="utf-8")
    warnings: list[str] = []
    monkeypatch.setattr(mod, "qprint", lambda message, **kwargs: warnings.append(message))

    assert mod.read_project_stub_requirement(tmp_path) is None
    assert len(warnings) == 1
    assert "select a package explicitly" in warnings[0].lower()


@pytest.mark.parametrize(
    ("overrides", "expected_name", "expected_version"),
    [
        ([], "micropython-esp32-esp32_generic_c6-stubs", "1.27.0"),
        (["--version", "1.28.0.*"], "micropython-esp32-esp32_generic_c6-stubs", "1.28.0"),
        (["--package", "micropython-rp2-stubs"], "micropython-rp2-stubs", "1.27.0"),
        (["--package", "micropython-rp2-stubs", "--version", "1.28.0.*"], "micropython-rp2-stubs", "1.28.0"),
    ],
)
def test_main_uses_saved_defaults_with_cli_overrides(monkeypatch, tmp_path: Path, overrides, expected_name, expected_version):
    mod = _load_setup_script_module()
    project = tmp_path / "firmware"
    project.mkdir()
    monkeypatch.chdir(tmp_path)
    config = project / "pyproject.toml"
    config.write_text(
        '[project]\nname = "firmware"\nversion = "0.1.0"\n'
        '[project.optional-dependencies]\nstubs = ["micropython-esp32-esp32_generic_c6-stubs==1.27.0.*"]\n',
        encoding="utf-8",
    )
    packages = [
        mod.StubPackage(name, version, "port", "BOARD")
        for name in ("micropython-esp32-esp32_generic_c6-stubs", "micropython-rp2-stubs")
        for version in ("1.27.0", "1.28.0")
    ]
    monkeypatch.setattr(mod, "_load_stub_packages", lambda: packages)
    monkeypatch.setattr(mod, "_load_pyproject_template", lambda: '[tool.pyright]\nstubPath = "typings"\n')
    monkeypatch.setattr(mod.sys.stdin, "isatty", lambda: False)
    monkeypatch.setattr(mod.sys.stdout, "isatty", lambda: False)
    installed = []
    monkeypatch.setattr(mod, "install_stubs", lambda package, target: installed.append((package.package, package.version, target)))

    assert mod.main(["--project-dir", str(project), "--type-checker", "pyright", "--update-gitignore", "never", *overrides]) == 0

    assert installed == [(expected_name, expected_version, project / "typings")]
    assert tomllib.loads(config.read_text(encoding="utf-8"))["project"]["optional-dependencies"]["stubs"] == [
        f"{expected_name}=={expected_version}.*"
    ]


@pytest.mark.parametrize("choose_another_package", [False, True])
def test_main_prefills_defaults_from_interactively_selected_project(monkeypatch, tmp_path: Path, choose_another_package: bool):
    mod = _load_setup_script_module()
    initial = tmp_path / "initial"
    project = tmp_path / "selected"
    for folder in (initial, project):
        folder.mkdir()
    initial_config = '[project.optional-dependencies]\nstubs = ["micropython-rp2-stubs==1.28.0.*"]\n'
    (initial / "pyproject.toml").write_text(initial_config, encoding="utf-8")
    (project / "pyproject.toml").write_text(
        '[project]\nname = "firmware"\nversion = "0.1.0"\n'
        '[project.optional-dependencies]\nstubs = ["micropython-esp32-esp32_generic_c6-stubs==1.27.0.*"]\n',
        encoding="utf-8",
    )
    saved_name = "micropython-esp32-esp32_generic_c6-stubs"
    selected_name = "micropython-esp32-stubs" if choose_another_package else saved_name
    packages = [
        mod.StubPackage("micropython-rp2-stubs", "1.28.0", "rp2", "GENERIC"),
        mod.StubPackage(saved_name, "1.27.0", "esp32", "ESP32_GENERIC_C6"),
        mod.StubPackage("micropython-esp32-stubs", "1.27.0", "esp32", "GENERIC"),
    ]
    monkeypatch.setattr(mod, "_load_stub_packages", lambda: packages)
    monkeypatch.setattr(mod, "_load_pyproject_template", lambda: '[tool.pyright]\nstubPath = "typings"\n')
    monkeypatch.setattr(mod.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(mod.sys.stdout, "isatty", lambda: True)
    monkeypatch.setattr(mod, "prompt_for_path", lambda *args, **kwargs: str(project))
    monkeypatch.setattr(mod, "prompt_for_selection", lambda message, *args, **kwargs: kwargs["default"] if "version" in message else "src")
    monkeypatch.setattr(mod.questionary, "checkbox", lambda *args, **kwargs: object())
    monkeypatch.setattr(mod.questionary, "confirm", lambda *args, **kwargs: object())
    captured = {}

    def autocomplete(*args, **kwargs):
        captured.update(kwargs)
        return object()

    class Form:
        def ask(self):
            return {"type_checker": ["pyright"], "package_name": selected_name, "confirm_apply": True}

    monkeypatch.setattr(mod.questionary, "autocomplete", autocomplete)
    monkeypatch.setattr(mod.questionary, "form", lambda **kwargs: Form())
    installed = []
    monkeypatch.setattr(mod, "install_stubs", lambda package, target: installed.append((package.package, package.version, target)))

    assert mod.main(["--project-dir", str(initial), "--update-gitignore", "never"]) == 0

    assert captured["default"] == saved_name
    assert set(captured["choices"]) == {saved_name, "micropython-esp32-stubs", "micropython-rp2-stubs"}
    assert installed == [(selected_name, "1.27.0", project / "typings")]
    assert (initial / "pyproject.toml").read_text(encoding="utf-8") == initial_config


@pytest.mark.parametrize(("selected_version", "expected_version"), [(None, "1.10.0"), ("1.9.0", "1.9.0")])
def test_interactive_version_follows_selected_package(monkeypatch, tmp_path: Path, selected_version, expected_version):
    mod = _load_setup_script_module()
    package_name = "micropython-rp2-stubs"
    (tmp_path / "pyproject.toml").write_text(
        '[project.optional-dependencies]\nstubs = ["micropython-old-stubs==1.9.0.*"]\n', encoding="utf-8"
    )
    packages = [mod.StubPackage(package_name, version, "rp2", "GENERIC") for version in ("1.9.0", "1.10.0", "1.11.0-preview", "1.8.0")] + [
        mod.StubPackage("micropython-old-stubs", "1.9.0", "old", "GENERIC")
    ]
    monkeypatch.setattr(mod, "_load_stub_packages", lambda: packages)
    monkeypatch.setattr(mod.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(mod.sys.stdout, "isatty", lambda: True)
    monkeypatch.setattr(mod, "prompt_for_path", lambda *args, **kwargs: str(tmp_path))
    events = []

    def selection(message, choices, default=None):
        if "version" not in message:
            return "src"
        events.append(("version", choices, default))
        return selected_version or default

    monkeypatch.setattr(mod, "prompt_for_selection", selection)
    monkeypatch.setattr(mod.questionary, "autocomplete", lambda *args, **kwargs: object())
    monkeypatch.setattr(mod.questionary, "confirm", lambda *args, **kwargs: object())

    class Form:
        def __init__(self, fields):
            self.fields = fields

        def ask(self):
            if "package_name" in self.fields:
                events.append(("package",))
                return {"package_name": package_name}
            events.append(("confirm",))
            return {"confirm_apply": True}

    monkeypatch.setattr(mod.questionary, "form", lambda **kwargs: Form(kwargs))
    installed = []
    monkeypatch.setattr(mod, "install_stubs", lambda package, target: installed.append((package.package, package.version)))

    assert mod.main(["--type-checker", "pyright", "--update-gitignore", "never"]) == 0
    assert events == [
        ("package",),
        ("version", ["1.10.0", "1.9.0", "1.8.0", "1.11.0-preview"], "1.10.0"),
        ("confirm",),
    ]
    assert installed == [(package_name, expected_version)]
    config = tomllib.loads((tmp_path / "pyproject.toml").read_text(encoding="utf-8"))
    assert config["project"]["optional-dependencies"]["stubs"] == [f"{package_name}=={expected_version}.*"]


@pytest.mark.parametrize(("keys", "expected"), [(["\r"], "1.10.0"), (["\x1b[B", "\r"], "1.9.0")])
def test_version_prompt_accepts_default_and_older_release(monkeypatch, keys: list[str], expected: str):
    mod = _load_setup_script_module()
    packages = [mod.StubPackage("micropython-rp2-stubs", version, "rp2", "GENERIC") for version in ("1.9.0", "1.10.0")]
    real_select = mod.questionary.select
    with create_pipe_input() as pipe:
        monkeypatch.setattr(
            mod.questionary,
            "select",
            lambda *args, **kwargs: real_select(*args, **kwargs, input=pipe, output=DummyOutput()),
        )

        def send_keys():
            for key in keys:
                time.sleep(0.1)
                pipe.send_text(key)

        sender = threading.Thread(target=send_keys, daemon=True)
        sender.start()
        answer = mod.prompt_for_package_version(packages, "micropython-rp2-stubs")
        sender.join(timeout=2)
    assert answer == expected


def test_interactive_explicit_version_skips_version_question(monkeypatch, tmp_path: Path):
    mod = _load_setup_script_module()
    packages = [mod.StubPackage("micropython-rp2-stubs", version, "rp2", "GENERIC") for version in ("1.9.0", "1.10.0")]
    monkeypatch.setattr(mod, "_load_stub_packages", lambda: packages)
    monkeypatch.setattr(mod.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(mod.sys.stdout, "isatty", lambda: True)
    monkeypatch.setattr(mod, "prompt_for_path", lambda *args, **kwargs: str(tmp_path))
    monkeypatch.setattr(mod, "prompt_for_selection", lambda *args, **kwargs: "src")
    monkeypatch.setattr(mod.questionary, "autocomplete", lambda *args, **kwargs: object())
    monkeypatch.setattr(mod.questionary, "confirm", lambda *args, **kwargs: object())
    monkeypatch.setattr(
        mod, "prompt_for_package_version", lambda *args, **kwargs: pytest.fail("Explicit --version must skip the version prompt")
    )

    class Form:
        def __init__(self, fields):
            self.fields = fields

        def ask(self):
            return {"package_name": "micropython-rp2-stubs"} if "package_name" in self.fields else {"confirm_apply": True}

    monkeypatch.setattr(mod.questionary, "form", lambda **kwargs: Form(kwargs))
    installed = []
    monkeypatch.setattr(mod, "install_stubs", lambda package, target: installed.append(package.version))
    assert mod.main(["--type-checker", "none", "--version", "1.9.0", "--update-gitignore", "never"]) == 0
    assert installed == ["1.9.0"]


def test_cancel_version_selection_leaves_project_unchanged(monkeypatch, tmp_path: Path):
    mod = _load_setup_script_module()
    package = mod.StubPackage("micropython-rp2-stubs", "1.10.0", "rp2", "GENERIC")
    monkeypatch.setattr(mod, "_load_stub_packages", lambda: [package])
    monkeypatch.setattr(mod.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(mod.sys.stdout, "isatty", lambda: True)
    monkeypatch.setattr(mod, "prompt_for_path", lambda *args, **kwargs: str(tmp_path))

    class Prompt:
        def ask(self):
            return None

    monkeypatch.setattr(mod.questionary, "select", lambda *args, **kwargs: Prompt())
    prompt_selection = mod.prompt_for_selection

    def selection(message, *args, **kwargs):
        if "version" not in message:
            return "src"
        return prompt_selection(message, *args, **kwargs)

    monkeypatch.setattr(mod, "prompt_for_selection", selection)
    monkeypatch.setattr(mod.questionary, "autocomplete", lambda *args, **kwargs: object())
    monkeypatch.setattr(mod.questionary, "confirm", lambda *args, **kwargs: pytest.fail("Confirmation must follow version selection"))

    class Form:
        def ask(self):
            return {"package_name": package.package}

    monkeypatch.setattr(mod.questionary, "form", lambda **kwargs: Form())
    with pytest.raises(SystemExit, match="Setup cancelled"):
        mod.main(["--type-checker", "none", "--update-gitignore", "never"])
    assert not list(tmp_path.iterdir())


def test_preview_only_package_warns_before_version_selection(monkeypatch):
    mod = _load_setup_script_module()
    packages = [mod.StubPackage("micropython-rp2-stubs", "1.11.0-preview", "rp2", "GENERIC")]
    warnings = []
    monkeypatch.setattr(mod, "qprint", lambda message, **kwargs: warnings.append(message))
    monkeypatch.setattr(mod, "prompt_for_selection", lambda message, choices, default: default)
    assert mod.prompt_for_package_version(packages, "micropython-rp2-stubs") == "1.11.0-preview"
    assert any("no released versions" in warning for warning in warnings)


def test_pick_package_by_name_prefers_latest_stable():
    mod: ModuleType = _load_setup_script_module()
    packages = [
        mod.StubPackage("micropython-rp2-stubs", "1.28.0", "rp2", "GENERIC"),
        mod.StubPackage("micropython-rp2-stubs", "1.28.0-preview", "rp2", "GENERIC"),
        mod.StubPackage("micropython-rp2-rpi_pico_w-stubs", "1.28.0", "rp2", "RPI_PICO_W"),
        mod.StubPackage("micropython-rp2-stubs", "1.27.0", "rp2", "GENERIC"),
    ]

    selected = mod.select_stub_package(packages, package_name="micropython-rp2-stubs", version="latest")

    assert selected.package == "micropython-rp2-stubs"
    assert selected.version == "1.28.0"
    assert selected.board == "GENERIC"


def test_package_sort_key_ignores_trailing_stubs_suffix():
    mod = _load_setup_script_module()
    packages = [
        "micropython-zeta-stubs",
        "micropython-alpha-stubs",
        "micropython-beta",
    ]

    ordered = sorted(packages, key=mod.package_sort_key)

    assert ordered == [
        "micropython-alpha-stubs",
        "micropython-beta",
        "micropython-zeta-stubs",
    ]


def test_render_pyproject_replaces_typings_and_source_paths():
    mod = _load_setup_script_module()
    template = (
        'include = ["src"]\n'
        'extraPaths = ["src/lib"]\n'
        'files = "src/*.py"\n'
        'mypy_path = "src/lib,typings"\n'
        'ignore = ["**/typings"]\n'
        'exclude = ["typings/**"]\n'
        'stubPath = "typings"\n'
        'typeshedPath = "typings"\n'
        'mypy_path = "typings"\n'
        'custom_typeshed_dir = "typings"\n'
        'extra-paths = ["typings"]\n'
        'typeshed = "./typings-stdlib"\n'
        'exclude = ["typings[\\/].*"]\n'
    )

    rendered = mod.render_pyproject(template, "stubs_custom", source_location="different")

    assert 'include = ["different"]' in rendered
    assert 'extraPaths = ["different/lib"]' in rendered
    assert 'files = "different/*.py"' in rendered
    assert 'mypy_path = "different/lib,stubs_custom"' in rendered

    assert '"**/stubs_custom"' in rendered
    assert 'stubPath = "stubs_custom"' in rendered
    assert 'typeshedPath = "stubs_custom"' in rendered
    assert 'mypy_path = "stubs_custom"' in rendered
    assert 'custom_typeshed_dir = "stubs_custom"' in rendered
    assert 'extra-paths = ["stubs_custom"]' in rendered
    assert 'typeshed = "./stubs_custom-stdlib"' in rendered
    assert 'exclude = ["stubs_custom/**"]' in rendered
    assert "stubs_custom[\\\\/].*" in rendered


def test_source_location_choices_lists_relative_directories(tmp_path: Path):
    mod = _load_setup_script_module()
    (tmp_path / "src").mkdir()
    (tmp_path / "app").mkdir()
    (tmp_path / ".hidden").mkdir()
    (tmp_path / "_private").mkdir()

    choices = mod.source_location_choices(tmp_path)

    assert choices == ["src", ".", "app"]


def test_build_ty_stdlib_typeshed(tmp_path: Path):
    mod = _load_setup_script_module()
    typings = tmp_path / "typings"
    output = tmp_path / "typings-stdlib"

    (typings / "stdlib" / "pkg").mkdir(parents=True)
    (typings / "stdlib" / "pkg" / "alpha.pyi").write_text("# alpha\n", encoding="utf-8")
    (typings / "time.pyi").write_text("# time\n", encoding="utf-8")

    mod.build_ty_stdlib_typeshed(typings_dir=typings, output_dir=output, clean=True)

    assert (output / "stdlib" / "pkg" / "alpha.pyi").exists()
    assert (output / "stdlib" / "time.pyi").exists()


def test_main_builds_ty_stdlib_after_install(monkeypatch, tmp_path: Path):
    mod = _load_setup_script_module()
    packages = [
        mod.StubPackage("micropython-rp2-stubs", "1.28.0", "rp2", "GENERIC"),
    ]
    sleep_calls: list[float] = []

    monkeypatch.setattr(mod, "_load_stub_packages", lambda: packages)
    monkeypatch.setattr(mod, "_load_pyproject_template", lambda: '[tool.ty.src]\ninclude = ["."]\n')
    monkeypatch.setattr(mod.time, "sleep", lambda seconds: sleep_calls.append(seconds))

    def _fake_install(package, target: Path):
        (target / "stdlib").mkdir(parents=True, exist_ok=True)
        (target / "stdlib" / "math.pyi").write_text("# math\n", encoding="utf-8")
        (target / "time.pyi").write_text("# time\n", encoding="utf-8")

    monkeypatch.setattr(mod, "install_stubs", _fake_install)

    rc = mod.main(
        [
            "--project-dir",
            str(tmp_path),
            "--package",
            "micropython-rp2-stubs",
            "--type-checker",
            "ty",
        ]
    )

    assert rc == 0
    assert sleep_calls == [1]
    assert (tmp_path / "typings-stdlib" / "stdlib" / "math.pyi").exists()
    assert (tmp_path / "typings-stdlib" / "stdlib" / "time.pyi").exists()


@pytest.mark.parametrize(
    ("existing_checker", "force"),
    [(False, False), (True, False), (True, True)],
    ids=["add-missing-checker", "keep-existing-checker", "force-replace-checker"],
)
def test_main_preserves_brownfield_project(monkeypatch, tmp_path: Path, existing_checker: bool, force: bool):
    mod = _load_setup_script_module()
    project = tmp_path / "firmware"
    project.mkdir()
    monkeypatch.chdir(tmp_path)
    config = project / "pyproject.toml"
    initial = """# Existing firmware project
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "existing-firmware"
version = "2.3.4"
requires-python = ">=3.9"
dependencies = ["requests>=2"]

[tool.ruff]
line-length = 99
"""
    if existing_checker:
        initial += """
[project.optional-dependencies]
dev = ["pytest>=7"]
stubs = ["micropython-old-stubs==1.0.0.*"]

[tool.pyright]
typeCheckingMode = "basic"
stubPath = "existing-stubs"
pythonPlatform = "Windows"

[tool.pyright.defineConstant]
DEBUG = true
"""
    initial += """
[tool.mypy]
strict = true
"""
    config.write_text(initial, encoding="utf-8")
    (project / ".gitignore").write_text(".venv/\n", encoding="utf-8")
    (project / "src").mkdir()
    source = project / "src" / "main.py"
    source.write_text("print('existing firmware')\n", encoding="utf-8")
    target = project / "custom-typings"
    target.mkdir()
    existing_stub = target / "custom.pyi"
    existing_stub.write_text("existing: int\n", encoding="utf-8")

    package = mod.StubPackage("micropython-rp2-stubs", "1.28.0", "rp2", "GENERIC")
    monkeypatch.setattr(mod, "_load_stub_packages", lambda: [package])
    monkeypatch.setattr(
        mod,
        "_load_pyproject_template",
        lambda: '[tool.pyright]\ntypeCheckingMode = "standard"\nstubPath = "typings"\n',
    )
    monkeypatch.setattr(mod.sys.stdin, "isatty", lambda: False)
    monkeypatch.setattr(mod.sys.stdout, "isatty", lambda: False)
    monkeypatch.setattr(mod.shutil, "which", lambda command: "uv" if command == "uv" else None)
    install_calls: list[list[str]] = []

    def fake_run(command, **kwargs):
        install_calls.append(command)
        (target / "machine.pyi").write_text("class Pin: ...\n", encoding="utf-8")
        return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

    monkeypatch.setattr(mod.subprocess, "run", fake_run)
    argv = [
        "--project-dir",
        str(project),
        "--package",
        package.package,
        "--version",
        "v1.28.0.*",
        "--type-checker",
        "pyright",
        "--target",
        target.name,
        "--update-gitignore",
        "always",
    ]
    if force:
        argv.append("--force")

    assert mod.main(argv) == 0

    expected = tomllib.loads(initial)
    expected["project"].setdefault("optional-dependencies", {})["stubs"] = ["micropython-rp2-stubs==1.28.0.*"]
    if not existing_checker or force:
        expected["tool"]["pyright"] = {"typeCheckingMode": "standard", "stubPath": target.name}
        if existing_checker:
            expected["tool"]["pyright"]["defineConstant"] = {"DEBUG": True}
    first_config = config.read_text(encoding="utf-8")
    assert tomllib.loads(first_config) == expected
    assert first_config.startswith("# Existing firmware project\n")

    assert mod.main(argv) == 0

    assert config.read_text(encoding="utf-8") == first_config
    assert (project / ".gitignore").read_text(encoding="utf-8") == ".venv/\ntypings*\n"
    assert source.read_text(encoding="utf-8") == "print('existing firmware')\n"
    assert existing_stub.read_text(encoding="utf-8") == "existing: int\n"
    assert (target / "machine.pyi").exists()
    assert install_calls == [["uv", "pip", "install", "-U", "micropython-rp2-stubs==1.28.0.*", "--target", str(target)]] * 2
    assert not (tmp_path / "pyproject.toml").exists()


def test_write_optional_dependencies_creates_section(tmp_path: Path):
    mod = _load_setup_script_module()
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text("[tool.black]\nline-length = 120\n", encoding="utf-8")

    pkg = mod.StubPackage("micropython-rp2-stubs", "1.28.0", "rp2", "GENERIC")
    mod.write_optional_dependencies(pyproject, package=pkg, target="typings")

    content = pyproject.read_text(encoding="utf-8")
    assert "[project.optional-dependencies]" in content
    assert "# install to folder typings" in content
    assert "stubs = [" in content
    assert '"micropython-rp2-stubs==1.28.0.*"' in content


def test_write_optional_dependencies_replaces_stubs_entry_only(tmp_path: Path):
    mod = _load_setup_script_module()
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text(
        """
[project.optional-dependencies]
dev = ["pytest"]
# install to folder typings
# uv pip install -r pyproject.toml --extra stubs --target typings
stubs = [
  "micropython-old-stubs==1.0.0.*"
]
""".strip()
        + "\n",
        encoding="utf-8",
    )

    pkg = mod.StubPackage("micropython-esp32-stubs", "1.28.0", "esp32", "GENERIC")
    mod.write_optional_dependencies(pyproject, package=pkg, target="typings")

    content = pyproject.read_text(encoding="utf-8")
    assert 'dev = ["pytest"]' in content
    assert "micropython-old-stubs" not in content
    assert '"micropython-esp32-stubs==1.28.0.*"' in content


def test_ensure_gitignore_typings_adds_once(tmp_path: Path):
    mod = _load_setup_script_module()
    gitignore = tmp_path / ".gitignore"
    gitignore.write_text("node_modules\n", encoding="utf-8")

    mod.ensure_gitignore_typings_with_mode(tmp_path, mode="always")
    mod.ensure_gitignore_typings_with_mode(tmp_path, mode="always")

    lines = gitignore.read_text(encoding="utf-8").splitlines()
    assert lines.count("typings*") == 1


def test_ensure_gitignore_typings_asks_and_can_skip(tmp_path: Path, monkeypatch):
    mod = _load_setup_script_module()
    gitignore = tmp_path / ".gitignore"
    gitignore.write_text("node_modules\n", encoding="utf-8")

    monkeypatch.setattr(mod, "prompt_for_gitignore_update", lambda project_dir, pattern: False)
    mod.ensure_gitignore_typings_with_mode(tmp_path, mode="ask")

    lines = gitignore.read_text(encoding="utf-8").splitlines()
    assert "typings*" not in lines


def test_ensure_gitignore_typings_asks_and_can_add(tmp_path: Path, monkeypatch):
    mod = _load_setup_script_module()
    gitignore = tmp_path / ".gitignore"
    gitignore.write_text("node_modules\n", encoding="utf-8")

    monkeypatch.setattr(mod, "prompt_for_gitignore_update", lambda project_dir, pattern: True)
    mod.ensure_gitignore_typings_with_mode(tmp_path, mode="ask")

    lines = gitignore.read_text(encoding="utf-8").splitlines()
    assert "typings*" in lines


def test_write_pyproject_keeps_existing_section_without_force(tmp_path: Path):
    mod = _load_setup_script_module()
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text(
        """
[tool.black]
line-length = 120

[tool.pyright]
typeCheckingMode = "basic"
""".strip()
        + "\n",
        encoding="utf-8",
    )

    section = """
[tool.pyright]
typeCheckingMode = "standard"
stubPath = "typings"
""".strip()

    mod.update_pyproject(pyproject, section_header="tool.pyright", section_text=section, force=False)

    result = pyproject.read_text(encoding="utf-8")
    assert "[tool.black]" in result
    assert "line-length = 120" in result
    assert 'typeCheckingMode = "basic"' in result
    assert 'typeCheckingMode = "standard"' not in result


def test_write_pyproject_overwrites_existing_section_with_force(tmp_path: Path):
    mod = _load_setup_script_module()
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text(
        """
[tool.black]
line-length = 120

[tool.pyright]
typeCheckingMode = "basic"
""".strip()
        + "\n",
        encoding="utf-8",
    )

    section = """
[tool.pyright]
typeCheckingMode = "standard"
stubPath = "typings"
""".strip()

    mod.update_pyproject(pyproject, section_header="tool.pyright", section_text=section, force=True)

    result = pyproject.read_text(encoding="utf-8")
    assert "[tool.black]" in result
    assert "line-length = 120" in result
    assert 'typeCheckingMode = "standard"' in result
    assert 'stubPath = "typings"' in result
    assert 'typeCheckingMode = "basic"' not in result


def test_write_pyproject_appends_missing_section(tmp_path: Path):
    mod = _load_setup_script_module()
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text(
        """
[tool.black]
line-length = 120
""".strip()
        + "\n",
        encoding="utf-8",
    )

    section = """
[tool.mypy]
mypy_path = "typings"
""".strip()

    mod.update_pyproject(pyproject, section_header="tool.mypy", section_text=section, force=False)

    result = pyproject.read_text(encoding="utf-8")
    assert "[tool.black]" in result
    assert "[tool.mypy]" in result
    assert 'mypy_path = "typings"' in result


def test_extract_tool_sections_reads_template_sections():
    mod = _load_setup_script_module()
    template = """
[tool.pyright]
typeCheckingMode = "standard"

[tool.mypy]
mypy_path = "typings"
""".strip()

    sections = mod.extract_tool_sections(template)

    assert set(sections) == {"mypy", "pyright"}
    assert "[tool.pyright]" in sections["pyright"]
    assert "[tool.mypy]" in sections["mypy"]


def test_extract_tool_sections_drops_trailing_separator_comments():
    mod = _load_setup_script_module()
    template = """
[tool.ty.terminal]
output-format = "full"
error-on-warning = false

# ###################################################################
# mypy global options:

[tool.mypy]
mypy_path = "typings"
""".strip()

    sections = mod.extract_tool_sections(template)

    assert "# mypy global options:" not in sections["ty.terminal"]
    assert sections["ty.terminal"].strip().endswith("error-on-warning = false")


def test_available_type_checkers_filters_known_names():
    mod = _load_setup_script_module()
    sections = {
        "pyright": "[tool.pyright]\n",
        "mypy": "[tool.mypy]\n",
        "ty.environment": "[tool.ty.environment]\n",
        "ty.src": "[tool.ty.src]\n",
        "ruff": "[tool.ruff]\n",
        "ruff.lint": "[tool.ruff.lint]\n",
        "black": "[tool.black]\n",
    }

    checkers = mod.available_type_checkers(sections)

    assert checkers == ["mypy", "pyright", "ruff", "ty"]


def test_sections_for_type_checker_includes_nested_ty_sections():
    mod = _load_setup_script_module()
    sections = {
        "mypy": '[tool.mypy]\nmypy_path = "typings"\n',
        "ty.environment": '[tool.ty.environment]\nextra-paths = ["typings"]\n',
        "ty.src": '[tool.ty.src]\ninclude = ["."]\n',
    }

    selected = mod.sections_for_type_checker(sections, "ty")

    assert selected == [
        ("tool.ty.environment", sections["ty.environment"]),
        ("tool.ty.src", sections["ty.src"]),
    ]


def test_sections_for_type_checker_includes_ruff_builtins():
    mod = _load_setup_script_module()
    sections = {
        "ruff": '[tool.ruff]\nbuiltins = ["ptr8", "uint", "const"]\n',
        "ruff.lint": '[tool.ruff.lint]\nextend-select = ["PYI"]\n',
    }

    selected = mod.sections_for_type_checker(sections, "ruff")

    assert selected == [
        ("tool.ruff", sections["ruff"]),
        ("tool.ruff.lint", sections["ruff.lint"]),
    ]


def test_filter_packages_by_wildcard_version():
    mod = _load_setup_script_module()
    packages = [
        mod.StubPackage("micropython-rp2-stubs", "1.28.0", "rp2", "GENERIC"),
        mod.StubPackage("micropython-rp2-stubs", "1.28.0-preview", "rp2", "GENERIC"),
        mod.StubPackage("micropython-rp2-stubs", "1.27.0", "rp2", "GENERIC"),
    ]

    filtered = mod.filter_packages_by_version(packages, version="v1.28.0.*")

    assert [pkg.version for pkg in filtered] == ["1.28.0"]


def test_build_parser_leaves_version_unset_for_project_defaults():
    mod = _load_setup_script_module()
    parser = mod.cli_parser()

    args = parser.parse_args([])

    assert args.version is None
    assert args.type_checker is None
    assert args.force is False
    assert args.update_gitignore == "ask"
    assert not hasattr(args, "packages_url")


def test_normalize_type_checker_selection_allows_none():
    mod = _load_setup_script_module()

    assert mod.normalize_type_checker_selection(None) is None
    assert mod.normalize_type_checker_selection("") is None
    assert mod.normalize_type_checker_selection("none") is None
    assert mod.normalize_type_checker_selection("  NoNe  ") is None
    assert mod.normalize_type_checker_selection("mypy") == "mypy"


def test_ordered_type_checker_choices_puts_pyright_first():
    mod = _load_setup_script_module()

    ordered = mod.ordered_type_checker_choices(["mypy", "pyright", "ty", "zuban"])

    assert ordered == ["pyright", "mypy", "ty", "zuban"]


def test_main_with_type_checker_none_installs_without_pyproject_changes(monkeypatch, tmp_path: Path):
    mod = _load_setup_script_module()
    packages = [
        mod.StubPackage("micropython-rp2-stubs", "1.28.0", "rp2", "GENERIC"),
    ]
    install_calls: list[tuple[str, Path]] = []
    captured: dict[str, object] = {}
    select_calls: list[dict[str, object]] = []

    monkeypatch.setattr(mod.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(mod.sys.stdout, "isatty", lambda: True)

    class _Prompt:
        def __init__(self, value):
            self.value = value

        def ask(self):
            return self.value

    class _FormPrompt:
        def ask(self):
            return {
                "project_dir": str(tmp_path),
                "source_location": "lib_src",
                "type_checker": [],
                "update_gitignore": False,
                "confirm_apply": True,
            }

    def _form(**kwargs):
        captured.setdefault("fields", []).append(sorted(kwargs))
        return _FormPrompt()

    def _path(*args, **kwargs):
        return _Prompt(str(tmp_path))

    def _select(*args, **kwargs):
        select_calls.append(kwargs)
        return _Prompt(kwargs["default"] if "version" in args[0] else "lib_src")

    def _checkbox(*args, **kwargs):
        captured["checker_choices"] = [(choice.title, choice.checked) for choice in kwargs["choices"]]
        return _Prompt([])

    monkeypatch.setattr(mod, "_load_stub_packages", lambda: packages)
    (tmp_path / "lib_src").mkdir()
    monkeypatch.setattr(
        mod,
        "_load_pyproject_template",
        lambda: '[tool.pyright]\nstubPath = "typings"\n\n[tool.mypy]\nmypy_path = "typings"\n',
    )
    monkeypatch.setattr(mod.questionary, "select", _select)
    monkeypatch.setattr(mod.questionary, "checkbox", _checkbox)
    monkeypatch.setattr(mod.questionary, "confirm", lambda *args, **kwargs: _Prompt(True))
    monkeypatch.setattr(mod.questionary, "path", _path)
    monkeypatch.setattr(mod.questionary, "form", _form)
    monkeypatch.setattr(
        mod, "update_pyproject", lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("pyproject should not be updated"))
    )
    monkeypatch.setattr(
        mod,
        "write_optional_dependencies",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("optional dependencies should not be written")),
    )
    monkeypatch.setattr(mod, "ensure_gitignore_typings_with_mode", lambda *args, **kwargs: None)
    monkeypatch.setattr(mod, "install_stubs", lambda package, target: install_calls.append((package.package, target)))

    rc = mod.main(
        [
            "--package",
            "micropython-rp2-stubs",
        ]
    )

    assert rc == 0
    assert captured["fields"] == [["type_checker"], ["confirm_apply", "update_gitignore"]]
    assert len(select_calls) == 2
    assert select_calls[0]["choices"] == ["src", ".", "lib_src"]
    assert select_calls[0]["default"] == "src"
    assert captured["checker_choices"] == [("pyright", True), ("mypy", False)]
    assert install_calls == [("micropython-rp2-stubs", tmp_path / "typings")]
    assert not (tmp_path / "pyproject.toml").exists()


@pytest.mark.parametrize("force", [False, True])
def test_main_configures_multiple_checkers_including_ty(monkeypatch, tmp_path: Path, force: bool):
    mod = _load_setup_script_module()
    config_path = tmp_path / "pyproject.toml"
    config_path.write_text(
        '[project]\nname = "firmware"\nversion = "1.0"\n'
        '[project.optional-dependencies]\ndev = ["pytest"]\n'
        '[tool.pyright]\ntypeCheckingMode = "basic"\n'
        "[tool.other]\nvalue = 42\n",
        encoding="utf-8",
    )
    package = mod.StubPackage("micropython-rp2-stubs", "1.28.0", "rp2", "GENERIC")
    monkeypatch.setattr(mod, "_load_stub_packages", lambda: [package])
    monkeypatch.setattr(mod.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(mod.sys.stdout, "isatty", lambda: True)
    monkeypatch.setattr(mod, "prompt_for_path", lambda *args, **kwargs: str(tmp_path))
    monkeypatch.setattr(mod, "prompt_for_selection", lambda message, *args, **kwargs: kwargs["default"] if "version" in message else "src")
    monkeypatch.setattr(mod.questionary, "checkbox", lambda *args, **kwargs: object())
    monkeypatch.setattr(mod.questionary, "confirm", lambda *args, **kwargs: object())

    class Form:
        def ask(self):
            return {"type_checker": ["pyright", "mypy", "ty", "ruff"], "confirm_apply": True}

    monkeypatch.setattr(mod.questionary, "form", lambda **kwargs: Form())
    install_calls = []

    def install(package, target):
        install_calls.append((package.package, target))
        target.mkdir()
        (target / "time.pyi").write_text("# time\n", encoding="utf-8")

    monkeypatch.setattr(mod, "install_stubs", install)
    monkeypatch.setattr(mod.time, "sleep", lambda _: None)
    argv = ["--package", package.package, "--update-gitignore", "never"]
    if force:
        argv.append("--force")

    assert mod.main(argv) == 0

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
    assert mod.read_project_type_checkers(tmp_path, ["pyright", "mypy", "ty", "ruff", "zuban"]) == {
        "pyright",
        "mypy",
        "ty",
        "ruff",
    }


@pytest.mark.parametrize(
    ("project_config", "expected"),
    [
        ("[tool.mypy]\nfiles = 'src'\n[tool.ty.rules]\nunused-ignore-comment = 'warn'\n", {"mypy", "ty"}),
        ("[tool.ruff.lint]\nselect = ['E']\n", {"ruff"}),
        ("[tool.other]\nvalue = 1\n", {"pyright"}),
        ("", {"pyright"}),
    ],
)
def test_checker_defaults_follow_selected_project(monkeypatch, tmp_path: Path, project_config: str, expected: set[str]):
    mod = _load_setup_script_module()
    initial = tmp_path / "initial"
    project = tmp_path / "selected"
    initial.mkdir()
    project.mkdir()
    (initial / "pyproject.toml").write_text("[tool.zuban]\n", encoding="utf-8")
    (project / "pyproject.toml").write_text(project_config, encoding="utf-8")
    package = mod.StubPackage("micropython-rp2-stubs", "1.28.0", "rp2", "GENERIC")
    monkeypatch.setattr(mod, "_load_stub_packages", lambda: [package])
    monkeypatch.setattr(mod.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(mod.sys.stdout, "isatty", lambda: True)
    monkeypatch.setattr(mod, "prompt_for_path", lambda *args, **kwargs: str(project))
    monkeypatch.setattr(mod, "prompt_for_selection", lambda *args, **kwargs: "src")
    captured = {}

    def checkbox(*args, **kwargs):
        captured.update({choice.title: choice.checked for choice in kwargs["choices"]})
        return object()

    monkeypatch.setattr(mod.questionary, "checkbox", checkbox)
    monkeypatch.setattr(mod.questionary, "confirm", lambda *args, **kwargs: object())

    class Form:
        def __init__(self, fields):
            self.fields = fields

        def ask(self):
            return {"type_checker": []} if "type_checker" in self.fields else {"confirm_apply": False}

    monkeypatch.setattr(mod.questionary, "form", lambda **kwargs: Form(kwargs))
    with pytest.raises(SystemExit):
        mod.main(["--project-dir", str(initial), "--package", package.package, "--update-gitignore", "never"])

    assert set(captured) == {"pyright", "mypy", "pyrefly", "ruff", "ty", "zuban"}
    assert {name for name, checked in captured.items() if checked} == expected
    assert (project / "pyproject.toml").read_text(encoding="utf-8") == project_config


@pytest.mark.parametrize(
    ("keys", "expected"),
    [
        (["\x1b[B", " ", "\x1b[B", " ", "\r"], {"pyright", "mypy", "pyrefly"}),
        ([" ", "\r"], set()),
    ],
)
def test_interactive_checkbox_selection(monkeypatch, tmp_path: Path, keys: list[str], expected: set[str]):
    mod = _load_setup_script_module()
    package = mod.StubPackage("micropython-rp2-stubs", "1.28.0", "rp2", "GENERIC")
    monkeypatch.setattr(mod, "_load_stub_packages", lambda: [package])
    monkeypatch.setattr(mod.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(mod.sys.stdout, "isatty", lambda: True)
    monkeypatch.setattr(mod, "prompt_for_path", lambda *args, **kwargs: str(tmp_path))
    monkeypatch.setattr(mod, "prompt_for_selection", lambda *args, **kwargs: "src")
    monkeypatch.setattr(mod, "prompt_for_package_version", lambda *args, **kwargs: "1.28.0")
    monkeypatch.setattr(mod.questionary, "confirm", lambda *args, **kwargs: object())
    monkeypatch.setattr(mod, "install_stubs", lambda *args, **kwargs: None)
    real_checkbox = mod.questionary.checkbox

    with create_pipe_input() as pipe:
        monkeypatch.setattr(
            mod.questionary,
            "checkbox",
            lambda *args, **kwargs: real_checkbox(*args, **kwargs, input=pipe, output=DummyOutput()),
        )

        class Form:
            def __init__(self, fields):
                self.fields = fields

            def ask(self):
                if "type_checker" in self.fields:
                    return {"type_checker": self.fields["type_checker"].ask()}
                return {"confirm_apply": True}

        monkeypatch.setattr(mod.questionary, "form", lambda **kwargs: Form(kwargs))

        def send_keys():
            for key in keys:
                time.sleep(0.1)
                pipe.send_text(key)

        sender = threading.Thread(target=send_keys, daemon=True)
        sender.start()
        assert mod.main(["--package", package.package, "--update-gitignore", "never"]) == 0
        sender.join(timeout=2)

    config_path = tmp_path / "pyproject.toml"
    if expected:
        config = tomllib.loads(config_path.read_text(encoding="utf-8"))
        assert set(config["tool"]) == expected
    else:
        assert not config_path.exists()


def test_cli_type_checker_none_skips_configuration_without_tty(monkeypatch, tmp_path: Path):
    mod = _load_setup_script_module()
    package = mod.StubPackage("micropython-rp2-stubs", "1.28.0", "rp2", "GENERIC")
    monkeypatch.setattr(mod, "_load_stub_packages", lambda: [package])
    monkeypatch.setattr(mod.sys.stdin, "isatty", lambda: False)
    monkeypatch.setattr(mod.sys.stdout, "isatty", lambda: False)
    install_calls = []
    monkeypatch.setattr(mod, "install_stubs", lambda pkg, target: install_calls.append((pkg.package, target)))

    assert (
        mod.main(
            [
                "--project-dir",
                str(tmp_path),
                "--package",
                package.package,
                "--type-checker",
                "none",
                "--update-gitignore",
                "never",
            ]
        )
        == 0
    )
    assert not (tmp_path / "pyproject.toml").exists()
    assert install_calls == [(package.package, tmp_path / "typings")]


def test_multiple_checker_choices_validate_before_writing(monkeypatch, tmp_path: Path, capsys):
    mod = _load_setup_script_module()
    package = mod.StubPackage("micropython-rp2-stubs", "1.28.0", "rp2", "GENERIC")
    monkeypatch.setattr(mod, "_load_stub_packages", lambda: [package])
    monkeypatch.setattr(mod.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(mod.sys.stdout, "isatty", lambda: True)
    monkeypatch.setattr(mod, "prompt_for_path", lambda *args, **kwargs: str(tmp_path))
    monkeypatch.setattr(mod, "prompt_for_selection", lambda message, *args, **kwargs: kwargs["default"] if "version" in message else "src")
    monkeypatch.setattr(mod.questionary, "checkbox", lambda *args, **kwargs: object())
    monkeypatch.setattr(mod.questionary, "confirm", lambda *args, **kwargs: object())

    class Form:
        def ask(self):
            return {"type_checker": ["pyright", "missing-checker"], "confirm_apply": True}

    monkeypatch.setattr(mod.questionary, "form", lambda **kwargs: Form())
    with pytest.raises(SystemExit) as exc:
        mod.main(["--package", package.package, "--update-gitignore", "never"])
    assert exc.value.code == 2
    assert "missing-checker" in capsys.readouterr().err
    assert not list(tmp_path.iterdir())


def test_main_creates_selected_source_folder_when_missing(monkeypatch, tmp_path: Path):
    mod = _load_setup_script_module()
    packages = [
        mod.StubPackage("micropython-rp2-stubs", "1.28.0", "rp2", "GENERIC"),
    ]

    monkeypatch.setattr(mod.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(mod.sys.stdout, "isatty", lambda: True)

    class _Prompt:
        def __init__(self, value):
            self.value = value

        def ask(self):
            return self.value

    class _FormPrompt:
        def ask(self):
            return {
                "type_checker": [],
                "update_gitignore": False,
                "confirm_apply": True,
            }

    select_calls: list[dict[str, object]] = []

    def _select(*args, **kwargs):
        select_calls.append(kwargs)
        return _Prompt(kwargs["default"] if "version" in args[0] else "src")

    monkeypatch.setattr(mod, "_load_stub_packages", lambda: packages)
    monkeypatch.setattr(mod, "_load_pyproject_template", lambda: '[tool.mypy]\nmypy_path = "typings"\n')
    monkeypatch.setattr(mod.questionary, "path", lambda *args, **kwargs: _Prompt(str(tmp_path)))
    monkeypatch.setattr(mod.questionary, "select", _select)
    monkeypatch.setattr(mod.questionary, "checkbox", lambda *args, **kwargs: _Prompt([]))
    monkeypatch.setattr(mod.questionary, "confirm", lambda *args, **kwargs: _Prompt(True))
    monkeypatch.setattr(mod.questionary, "form", lambda **kwargs: _FormPrompt())
    monkeypatch.setattr(mod, "update_pyproject", lambda *args, **kwargs: None)
    monkeypatch.setattr(mod, "write_optional_dependencies", lambda *args, **kwargs: None)
    monkeypatch.setattr(mod, "ensure_gitignore_typings_with_mode", lambda *args, **kwargs: None)
    monkeypatch.setattr(mod, "install_stubs", lambda package, target: None)

    rc = mod.main(["--package", "micropython-rp2-stubs"])

    assert rc == 0
    assert select_calls[0]["choices"] == ["src", "."]
    assert (tmp_path / "src").is_dir()


def test_main_collects_upfront_questions_before_changes(monkeypatch, tmp_path: Path):
    mod = _load_setup_script_module()
    captured: dict[str, object] = {}
    updated_sections: list[str] = []
    select_calls: list[dict[str, object]] = []

    packages = [
        mod.StubPackage("micropython-rp2-stubs", "1.28.0", "rp2", "GENERIC"),
    ]

    monkeypatch.setattr(mod.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(mod.sys.stdout, "isatty", lambda: True)

    class _Prompt:
        def __init__(self, value):
            self.value = value

        def ask(self):
            return self.value

    class _FormPrompt:
        def ask(self):
            return {
                "project_dir": str(tmp_path),
                "source_location": "different",
                "type_checker": ["mypy"],
                "package_name": "micropython-rp2-stubs",
                "update_gitignore": True,
                "confirm_apply": True,
            }

    def _form(**kwargs):
        captured.setdefault("fields", []).append(sorted(kwargs))
        return _FormPrompt()

    def _path(*args, **kwargs):
        return _Prompt(str(tmp_path))

    def _select(*args, **kwargs):
        select_calls.append(kwargs)
        return _Prompt(kwargs["default"] if "version" in args[0] else "different")

    def _checkbox(*args, **kwargs):
        captured["checker_choices"] = [(choice.title, choice.checked) for choice in kwargs["choices"]]
        return _Prompt(["mypy"])

    monkeypatch.setattr(mod.questionary, "select", _select)
    monkeypatch.setattr(mod.questionary, "checkbox", _checkbox)
    monkeypatch.setattr(mod.questionary, "autocomplete", lambda *args, **kwargs: _Prompt("micropython-rp2-stubs"))
    monkeypatch.setattr(mod.questionary, "confirm", lambda *args, **kwargs: _Prompt(True))
    monkeypatch.setattr(mod.questionary, "path", _path)
    monkeypatch.setattr(mod.questionary, "form", _form)

    monkeypatch.setattr(mod, "_load_stub_packages", lambda: packages)
    (tmp_path / "different").mkdir()
    monkeypatch.setattr(
        mod,
        "_load_pyproject_template",
        lambda: (
            '[tool.pyright]\ninclude = ["src"]\nextraPaths = ["src/lib"]\nstubPath = "typings"\n\n[tool.mypy]\nfiles = "src/*.py"\nmypy_path = "src/lib,typings"\n'
        ),
    )
    monkeypatch.setattr(mod, "install_stubs", lambda package, target: None)
    monkeypatch.setattr(mod, "write_optional_dependencies", lambda *args, **kwargs: None)
    monkeypatch.setattr(mod, "ensure_gitignore_typings_with_mode", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        mod,
        "update_pyproject",
        lambda pyproject_path, section_header, section_text, force=False: updated_sections.append(section_text),
    )

    rc = mod.main([])

    assert rc == 0
    assert captured["fields"] == [["package_name", "type_checker"], ["confirm_apply", "update_gitignore"]]
    assert len(select_calls) == 2
    assert select_calls[0]["choices"] == ["src", ".", "different"]
    assert select_calls[0]["default"] == "src"
    assert captured["checker_choices"] == [("pyright", True), ("mypy", False)]
    assert len(updated_sections) == 1
    assert 'files = "different/*.py"' in updated_sections[0]
    assert 'mypy_path = "different/lib,typings"' in updated_sections[0]


def test_install_stubs_retries_on_metadata_error(monkeypatch, tmp_path: Path):
    mod = _load_setup_script_module()
    pkg = mod.StubPackage("micropython-esp32-stubs", "1.28.0", "esp32", "GENERIC")
    target = tmp_path / "typings"
    target.mkdir(parents=True, exist_ok=True)
    (target / "leftover.txt").write_text("x", encoding="utf-8")

    calls: list[dict[str, object]] = []

    def _run(cmd, **kwargs):
        calls.append({"cmd": cmd, **kwargs})
        if len(calls) == 1:
            return subprocess.CompletedProcess(
                cmd,
                1,
                stdout="",
                stderr="Failed to read metadata from installed package",
            )
        return subprocess.CompletedProcess(cmd, 0, stdout="ok\n", stderr="")

    monkeypatch.setattr(mod.subprocess, "run", _run)

    mod.install_stubs(pkg, target=target)

    assert len(calls) == 2
    assert calls[0].get("check") is False
    assert calls[1].get("check") is True
    assert not (target / "leftover.txt").exists()


def test_install_stubs_raises_on_non_metadata_error(monkeypatch, tmp_path: Path):
    mod = _load_setup_script_module()
    pkg = mod.StubPackage("micropython-esp32-stubs", "1.28.0", "esp32", "GENERIC")
    target = tmp_path / "typings"

    def _run(cmd, **kwargs):
        return subprocess.CompletedProcess(cmd, 2, stdout="", stderr="network timeout")

    monkeypatch.setattr(mod.subprocess, "run", _run)

    try:
        mod.install_stubs(pkg, target=target)
        assert False, "Expected CalledProcessError"
    except subprocess.CalledProcessError as exc:
        assert exc.returncode == 2
