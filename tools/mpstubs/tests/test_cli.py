from __future__ import annotations

import importlib.util
import json
import socket
import subprocess
import sys
from importlib.resources import files
from pathlib import Path
from types import ModuleType

import pytest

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
        mod.main([str(tmp_path), "--type-checker", "pyrefly"])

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

    assert mod.main([str(project), "--type-checker", "pyright", "--update-gitignore", "never", *overrides]) == 0

    assert installed == [(expected_name, expected_version, project / "typings")]
    assert tomllib.loads(config.read_text(encoding="utf-8"))["project"]["optional-dependencies"]["stubs"] == [
        f"{expected_name}=={expected_version}.*"
    ]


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
    assert args.project_dir == "."
    assert args.type_checker is None
    assert args.force is False
    assert args.update_gitignore == "ask"
    assert not hasattr(args, "packages_url")


def test_parser_accepts_positional_project_path_and_rejects_removed_option():
    parser = _load_setup_script_module().cli_parser()
    assert parser.parse_args(["my project", "--type-checker", "mypy"]).project_dir == "my project"
    with pytest.raises(SystemExit) as exc:
        parser.parse_args(["--project-dir", "my project"])
    assert exc.value.code == 2


def test_parser_rejects_conflicting_scaffold_options():
    parser = _load_setup_script_module().cli_parser()
    with pytest.raises(SystemExit) as exc:
        parser.parse_args(["--scaffold", "--no-scaffold"])
    assert exc.value.code == 2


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
