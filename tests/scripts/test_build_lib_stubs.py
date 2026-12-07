from __future__ import annotations

import importlib.util
import ast
import json
import subprocess
import sys
import tomllib
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("build_lib_stubs", ROOT / "experiment/build_lib_stubs.py")
assert spec is not None and spec.loader is not None
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


def test_discover_manifests_recursively(tmp_path: Path):
    nested = tmp_path / "nested"
    nested.mkdir()
    first = tmp_path / "alpha-stubs.py"
    second = nested / "beta-stubs.py"
    for path in (second, first, tmp_path / "ignored.txt"):
        path.touch()
    (tmp_path / "directory.py").mkdir()
    assert builder.discover_manifests(tmp_path) == [first, second]
    assert builder.discover_manifests(second) == [second]


@pytest.mark.parametrize("kind", ["missing", "empty", "wrong-extension", "invalid-name", "collision"])
def test_discover_manifests_rejects_invalid_input(tmp_path: Path, kind: str):
    selection = tmp_path
    if kind == "missing":
        selection = tmp_path / "missing"
    elif kind == "wrong-extension":
        selection = tmp_path / "manifest.txt"
        selection.touch()
    elif kind == "invalid-name":
        (tmp_path / "-invalid.py").touch()
    elif kind == "collision":
        (tmp_path / "nested").mkdir()
        (tmp_path / "library-stubs.py").touch()
        (tmp_path / "nested/Library_Stubs.py").touch()
    with pytest.raises((ValueError, FileNotFoundError)):
        builder.discover_manifests(selection)


@pytest.mark.parametrize("selection", ["default", "file", "folder"])
def test_main_dispatches_separate_packages(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, selection: str):
    manifests = tmp_path / "manifests"
    manifests.mkdir()
    first = manifests / "alpha-stubs.py"
    second = manifests / "beta-stubs.py"
    first.touch()
    second.touch()
    monkeypatch.setattr(builder, "MANIFESTS", manifests)
    calls = []
    monkeypatch.setattr(builder, "build", lambda *args: calls.append(args))
    argv = ["build_lib_stubs.py"]
    if selection != "default":
        argv += ["--manifest", str(first if selection == "file" else manifests)]
        argv += ["--output", str(tmp_path / "output"), "--version", "2.0"]
        argv += ["--enrich-from", str(tmp_path / "reference")]
    monkeypatch.setattr(sys, "argv", argv)
    monkeypatch.chdir(tmp_path)
    builder.main()
    expected = [first] if selection == "file" else [first, second]
    parent = ROOT / "publish" if selection == "default" else tmp_path / "output"
    assert [call[1] for call in calls] == expected
    assert [call[4] for call in calls] == [parent / manifest.stem for manifest in expected]
    assert all(call[6] == (None if selection == "default" else "2.0") for call in calls)
    assert all(call[5] == [ROOT / "reference/micropython" if selection == "default" else tmp_path / "reference"] for call in calls)


def test_main_validates_all_manifests_before_building(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys):
    (tmp_path / "alpha.py").touch()
    (tmp_path / "nested").mkdir()
    (tmp_path / "nested/alpha.py").touch()
    monkeypatch.setattr(sys, "argv", ["build_lib_stubs.py", "--manifest", str(tmp_path)])
    calls = []
    monkeypatch.setattr(builder, "build", lambda *args: calls.append(args))
    with pytest.raises(SystemExit) as error:
        builder.main()
    assert error.value.code == 2
    assert "Conflicting package names" in capsys.readouterr().err
    assert not calls


def test_main_stops_at_first_failure(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    for name in ("alpha", "beta", "gamma"):
        (tmp_path / f"{name}.py").touch()
    calls = []

    def build(*args):
        calls.append(args[1].stem)
        if args[1].stem == "beta":
            raise RuntimeError("Build failed")

    monkeypatch.setattr(builder, "build", build)
    monkeypatch.setattr(sys, "argv", ["build_lib_stubs.py", "--manifest", str(tmp_path)])
    with pytest.raises(RuntimeError, match="Build failed"):
        builder.main()
    assert calls == ["alpha", "beta"]


def test_build_keeps_package_identity_and_metadata_isolated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    lib = tmp_path / "lib"
    lib.mkdir()
    (lib / "LICENSE").write_text("Test upstream license\n")
    (lib / "sample.py").write_text("def example(): pass\n")
    monkeypatch.setattr(builder, "version", lambda _: "1.0")
    monkeypatch.setattr(builder, "revision", lambda _: "test-revision")
    monkeypatch.setattr(builder, "enrich_stubs", lambda *_: [])

    def collect(manifest, mpy, source_lib, destination):
        destination.mkdir()
        return [{"source": str(source_lib / "sample.py"), "target": "sample.py"}]

    def generate(destination):
        (destination / "sample.pyi").write_text("def example() -> None: ...\n")

    def run(command, **kwargs):
        if command[0] == "uv":
            dist = kwargs["cwd"] / "dist"
            dist.mkdir()
            (dist / "test.whl").touch()

    monkeypatch.setattr(builder, "collect_sources", collect)
    monkeypatch.setattr(builder, "generate_stubs", generate)
    monkeypatch.setattr(builder.subprocess, "run", run)
    outputs = []
    for name in ("alpha-stubs", "beta-stubs"):
        manifest = tmp_path / f"{name}.py"
        manifest.write_text('require("sample")\n')
        output = tmp_path / "output" / name
        builder.build(ROOT, manifest, tmp_path / "mpy", lib, output, [])
        metadata = tomllib.loads((output / "pyproject.toml").read_text())
        assert metadata["project"]["name"] == name
        assert metadata["project"]["version"] == builder.INITIAL_VERSION
        assert (output / builder.MARKER).read_text().strip() == name
        assert (output / "README.md").read_text().startswith(f"# {name}\n")
        metadata["project"]["version"] = "2.0" if name == "alpha-stubs" else "3.0"
        metadata["project"]["description"] = f"Custom {name}"
        (output / "pyproject.toml").write_text(builder.tomli_w.dumps(metadata))
        outputs.append((manifest, output))
    for manifest, output in outputs:
        builder.build(ROOT, manifest, tmp_path / "mpy", lib, output, [])
        metadata = tomllib.loads((output / "pyproject.toml").read_text())
        assert metadata["project"]["version"] == ("2.0" if manifest.stem == "alpha-stubs" else "3.0")
        assert metadata["project"]["description"] == f"Custom {manifest.stem}"
        assert not output.with_name(output.name + ".previous").exists()
    manifest, output = outputs[0]
    builder.build(ROOT, manifest, tmp_path / "mpy", lib, output, [], "4.0")
    assert tomllib.loads((output / "pyproject.toml").read_text())["project"]["version"] == "4.0"
    (output / builder.MARKER).write_text("another-package\n")
    with pytest.raises(ValueError, match="unowned output"):
        builder.build(ROOT, manifest, tmp_path / "mpy", lib, output, [])
    staged = tmp_path / "staged"
    staged.mkdir()
    with pytest.raises(ValueError, match="unowned output"):
        builder.replace_output(staged, output, manifest.stem)
    assert staged.is_dir()
    assert (output / builder.MARKER).read_text() == "another-package\n"


def test_manifest_resolves_transitive_dependency(tmp_path: Path):
    cwd = Path.cwd()
    mpy = ROOT / "repos/micropython"
    lib = ROOT / "repos/micropython-lib"
    if not lib.is_dir() or not mpy.is_dir():
        pytest.skip("Local source checkouts are required")
    manifest = tmp_path / "manifest.py"
    manifest.write_text('require("usb-device-cdc")\n')
    dependency = builder.collect_sources(manifest, mpy, lib, tmp_path / "dependency")
    assert {r["target"] for r in dependency} == {"usb/device/__init__.py", "usb/device/core.py", "usb/device/cdc.py"}
    assert Path.cwd() == cwd


def test_library_manifest_covers_all_non_bundle_packages():
    source = ROOT / "repos/micropython-lib/micropython"
    if not source.is_dir():
        pytest.skip("Local micropython-lib checkout is required")
    manifest = ROOT / "experiment/package_manifests/micropython-lib-stubs.py"
    tree = ast.parse(manifest.read_text())
    required = [
        node.value.args[0].value
        for node in tree.body
        if isinstance(node, ast.Expr)
        and isinstance(node.value, ast.Call)
        and isinstance(node.value.func, ast.Name)
        and node.value.func.id == "require"
    ]
    expected = {path.parent.name for path in source.rglob("manifest.py") if "bundles" not in path.relative_to(source).parts}
    assert set(required) == expected
    assert len(required) == len(expected)


def test_library_manifest_builds_bluetooth_wheel(tmp_path: Path):
    mpy = ROOT / "repos/micropython"
    lib = ROOT / "repos/micropython-lib"
    if not lib.is_dir() or not mpy.is_dir():
        pytest.skip("Local source checkouts are required")
    manifest = ROOT / "experiment/package_manifests/micropython-lib-stubs.py"
    output = tmp_path / manifest.stem
    builder.build(ROOT, manifest, mpy, lib, output, [])
    expected = {
        "aioble/__init__.pyi",
        "aioble/core.pyi",
        "aioble/central.pyi",
        "aioble/client.pyi",
        "aioble/l2cap.pyi",
        "aioble/peripheral.pyi",
        "aioble/security.pyi",
        "aioble/server.pyi",
    }
    (wheel,) = (output / "dist").glob("*.whl")
    with zipfile.ZipFile(wheel) as archive:
        assert expected <= set(archive.namelist())


def test_cli_builds_separate_wheels(tmp_path: Path):
    if not (ROOT / "repos/micropython").is_dir() or not (ROOT / "repos/micropython-lib").is_dir():
        pytest.skip("Local source checkouts are required")
    manifests = tmp_path / "manifests"
    (manifests / "nested").mkdir(parents=True)
    (manifests / "alpha-stubs.py").write_text('require("aiorepl")\n')
    (manifests / "nested/beta-stubs.py").write_text('require("logging")\n')
    output = tmp_path / "packages"
    subprocess.run(
        [
            sys.executable,
            str(ROOT / "experiment/build_lib_stubs.py"),
            "--manifest",
            str(manifests),
            "--output",
            str(output),
        ],
        cwd=tmp_path,
        check=True,
    )
    assert {path.name for path in output.iterdir()} == {"alpha-stubs", "beta-stubs"}
    for name, module in (("alpha-stubs", "aiorepl"), ("beta-stubs", "logging")):
        package = output / name
        assert (package / f"{module}.pyi").is_file() or (package / module / "__init__.pyi").is_file()
        assert (package / builder.MARKER).read_text().strip() == name
        assert tomllib.loads((package / "pyproject.toml").read_text())["project"]["name"] == name
        (wheel,) = (package / "dist").glob("*.whl")
        with zipfile.ZipFile(wheel) as archive:
            metadata = archive.read(next(path for path in archive.namelist() if path.endswith(".dist-info/METADATA"))).decode()
            assert f"Name: {name}\n" in metadata
            assert f"Version: {builder.INITIAL_VERSION}\n" in metadata
            assert not any(path.endswith(".py") for path in archive.namelist())
            assert builder.MARKER not in archive.namelist()


@pytest.mark.parametrize("result", [True, False])
def test_missing_generated_output_is_failure(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, result: bool):
    (tmp_path / "sample.py").write_text("def example(): pass\n")
    monkeypatch.setattr(builder, "generate_pyi_files", lambda _: result)
    with pytest.raises(RuntimeError, match="Missing generated|failed to generate"):
        builder.generate_stubs(tmp_path)


def test_origin_docstrings(tmp_path: Path):
    lib = tmp_path / "lib"
    folder = tmp_path / "stubs"
    (folder / "usb/device").mkdir(parents=True)
    (folder / "aiorepl.pyi").write_text("def task(): ...\n")
    (folder / "usb/device/__init__.pyi").write_text('"""Existing documentation."""\nfrom .core import get as get\n')
    (folder / "usb/__init__.pyi").write_text("")
    records = [
        {"target": "aiorepl.py", "source": str(lib / "micropython/aiorepl/aiorepl.py")},
        {"target": "usb/device/__init__.py", "source": str(lib / "micropython/usb/usb-device/usb/device/__init__.py")},
    ]
    builder.add_origin_docstrings(folder, lib, records)
    assert ast.get_docstring(ast.parse((folder / "aiorepl.pyi").read_text())) == (
        "Module: 'aiorepl' from micropython-lib\n\nlocation: micropython/aiorepl/aiorepl.py"
    )
    device = ast.parse((folder / "usb/device/__init__.pyi").read_text())
    assert ast.get_docstring(device) == (
        "Module: 'usb.device' from micropython-lib\n\n"
        "location: micropython/usb/usb-device/usb/device/__init__.py\n\nExisting documentation."
    )
    assert isinstance(device.body[1], ast.ImportFrom)
    assert ast.get_docstring(ast.parse((folder / "usb/__init__.pyi").read_text())) == (
        "Module: 'usb' from micropython-lib\n\nlocation: micropython/usb/usb-device/usb/"
    )


def test_built_wheel():
    package = ROOT / "publish/micropython-lib-stubs"
    if not (package / "dist").is_dir():
        pytest.skip("Run experiment/build_lib_stubs.py first")
    expected = {p.relative_to(package).as_posix() for p in package.rglob("*.pyi")}
    (wheel,) = (package / "dist").glob("*.whl")
    assert not list((package / "dist").glob("*.tar.gz"))
    with zipfile.ZipFile(wheel) as archive:
        names = set(archive.namelist())
        assert builder.MARKER not in names
        assert {p for p in names if p.endswith(".pyi")} == expected
        assert not any(p.endswith(".py") for p in names)
        metadata = archive.read(next(p for p in names if p.endswith(".dist-info/METADATA"))).decode()
        expected_version = tomllib.loads((package / "pyproject.toml").read_text())["project"]["version"]
        assert f"Version: {expected_version}\n" in metadata


def test_installed_wheel_with_board_stubs(tmp_path: Path):
    package = ROOT / "publish/micropython-lib-stubs"
    if not (package / "dist").is_dir():
        pytest.skip("Run experiment/build_lib_stubs.py first")
    (wheel,) = (package / "dist").glob("*.whl")
    target = tmp_path / "typings"
    board = ROOT / "publish/micropython-v1_29_0-rp2-stubs"
    subprocess.run(["uv", "pip", "install", "--target", str(target), str(board)], check=True)
    subprocess.run(["uv", "pip", "install", "--no-deps", "--target", str(target), str(wheel)], check=True)
    (tmp_path / "pyrightconfig.json").write_text(
        json.dumps(
            {
                "include": ["smoke.py"],
                "stubPath": "typings",
                "typeCheckingMode": "standard",
                "pythonVersion": "3.9",
                "reportMissingModuleSource": "none",
            }
        )
    )
    (tmp_path / "smoke.py").write_text(
        "import aiorepl\nimport logging\nimport usb.device\n"
        "from usb.device.cdc import CDCInterface\nfrom usb.device.core import Interface\n"
        'repl = aiorepl.task()\nlogger = logging.getLogger("experiment")\n'
        'logger.info("Ready")\ndevice = usb.device.get()\ncdc = CDCInterface()\n'
        "cdc.init(baudrate=115200)\ninterface: Interface = cdc\n"
    )
    subprocess.run([sys.executable, "-m", "pyright", "--project", str(tmp_path / "pyrightconfig.json")], check=True)
