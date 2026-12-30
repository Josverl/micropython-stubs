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


def test_stub_layout_preserves_source_packages_and_namespaces(tmp_path: Path):
    files = [
        "sample.pyi",
        "requests/__init__.pyi",
        "requests/sessions.pyi",
        "usb/__init__.pyi",
        "usb/device/__init__.pyi",
        "usb/device/core.pyi",
    ]
    for name in files:
        stub = tmp_path / name
        stub.parent.mkdir(parents=True, exist_ok=True)
        stub.touch()
    records = [{"target": name.removesuffix("i")} for name in files if name != "usb/__init__.pyi"]
    assert builder.stub_layout(tmp_path, records) == {
        Path("requests-stubs/__init__.pyi"): Path("requests/__init__.pyi"),
        Path("requests-stubs/sessions.pyi"): Path("requests/sessions.pyi"),
        Path("sample-stubs/__init__.pyi"): Path("sample.pyi"),
        Path("usb-stubs/device/__init__.pyi"): Path("usb/device/__init__.pyi"),
        Path("usb-stubs/device/core.pyi"): Path("usb/device/core.pyi"),
    }


@pytest.mark.parametrize("child", ["__init__.pyi", "child.pyi"])
def test_stub_layout_rejects_module_package_collision(tmp_path: Path, child: str):
    (tmp_path / "sample").mkdir()
    (tmp_path / "sample.pyi").touch()
    (tmp_path / "sample" / child).touch()
    records = [{"target": "sample.py"}, {"target": f"sample/{child.removesuffix('i')}"}]
    with pytest.raises(ValueError, match="sample.pyi.*sample/|sample/.*sample.pyi"):
        builder.stub_layout(tmp_path, records)


@pytest.mark.parametrize("second", ["sample.pyi", "sample-stubs/__init__.pyi", "sample-stubs/child.pyi"])
def test_overlap_report_rejects_flat_and_package_providers(tmp_path: Path, second: str):
    first = tmp_path / "board"
    other = tmp_path / "library"
    first.mkdir()
    (first / "sample.pyi").touch()
    stub = other / second
    stub.parent.mkdir(parents=True)
    stub.touch()
    with pytest.raises(ValueError, match="Overlapping stub providers") as error:
        builder.check_overlaps([first, other])
    assert str(first) in str(error.value)
    assert str(other) in str(error.value)


def test_overlap_report_accepts_disjoint_namespaces(tmp_path: Path):
    packages = [tmp_path / "first", tmp_path / "second"]
    for package, child in zip(packages, ["left", "right"]):
        stub = package / "usb-stubs" / child / "__init__.pyi"
        stub.parent.mkdir(parents=True)
        stub.touch()
    builder.check_overlaps(packages)


def test_overlap_cli_checks_without_building(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(sys, "argv", ["build_lib_stubs.py", "--check-overlaps", str(tmp_path)])
    monkeypatch.setattr(builder, "build", lambda *_: pytest.fail("Must not build"))
    builder.main()
    monkeypatch.setattr(sys, "argv", ["build_lib_stubs.py", "--check-overlaps", str(tmp_path / "missing")])
    with pytest.raises(SystemExit) as error:
        builder.main()
    assert error.value.code == 2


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
        assert (output / "sample-stubs/__init__.pyi").is_file()
        assert not (output / "sample.pyi").exists()
        metadata["project"]["version"] = "2.0" if name == "alpha-stubs" else "3.0"
        metadata["project"]["description"] = f"Custom {name}"
        metadata["tool"]["hatch"]["build"]["targets"]["wheel"]["packages"] = ["legacy"]
        (output / "pyproject.toml").write_text(builder.tomli_w.dumps(metadata))
        outputs.append((manifest, output))
    for manifest, output in outputs:
        builder.build(ROOT, manifest, tmp_path / "mpy", lib, output, [])
        metadata = tomllib.loads((output / "pyproject.toml").read_text())
        assert metadata["project"]["version"] == ("2.0" if manifest.stem == "alpha-stubs" else "3.0")
        assert metadata["project"]["description"] == f"Custom {manifest.stem}"
        assert "packages" not in metadata["tool"]["hatch"]["build"]["targets"]["wheel"]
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
        "aioble-stubs/__init__.pyi",
        "aioble-stubs/core.pyi",
        "aioble-stubs/central.pyi",
        "aioble-stubs/client.pyi",
        "aioble-stubs/l2cap.pyi",
        "aioble-stubs/peripheral.pyi",
        "aioble-stubs/security.pyi",
        "aioble-stubs/server.pyi",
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
        assert (package / f"{module}-stubs" / "__init__.pyi").is_file()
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


def test_installed_layout_resolves_typed_imports(tmp_path: Path):
    sources = tmp_path / "sources"
    lib = tmp_path / "upstream"
    lib.mkdir()
    (lib / "LICENSE").write_text("Fixture license\n")
    stubs = {
        "sample.pyi": "def convert(value: int) -> str: ...\n",
        "usample.pyi": "from sample import convert as convert\n",
        "demo/__init__.pyi": "from .child import convert as convert\n",
        "demo/child.pyi": "from sample import convert as convert\n",
        "usb/__init__.pyi": "",
        "usb/device/__init__.pyi": "from .core import convert as convert\n",
        "usb/device/core.pyi": "from sample import convert as convert\n",
    }
    records = []
    for relative, content in stubs.items():
        stub = sources / relative
        stub.parent.mkdir(parents=True, exist_ok=True)
        stub.write_text(content)
        if relative != "usb/__init__.pyi":
            source = lib / relative.removesuffix("i")
            source.parent.mkdir(parents=True, exist_ok=True)
            source.write_text("# Fixture source\n")
            records.append({"target": relative.removesuffix("i"), "source": str(source)})
    package = tmp_path / "package"
    builder.assemble_package(sources, package, ROOT, lib, {}, records, "0.1", "fixture-stubs")
    subprocess.run(["uv", "build", "--wheel", "--no-sources"], cwd=package, check=True)
    (wheel,) = (package / "dist").glob("*.whl")
    expected = {
        "sample-stubs/__init__.pyi",
        "usample-stubs/__init__.pyi",
        "demo-stubs/__init__.pyi",
        "demo-stubs/child.pyi",
        "usb-stubs/device/__init__.pyi",
        "usb-stubs/device/core.pyi",
    }
    with zipfile.ZipFile(wheel) as archive:
        assert {name for name in archive.namelist() if name.endswith(".pyi")} == expected
        assert {"LICENSE.md", "UPSTREAM_LICENSE.md", "UPSTREAM_NOTICES.md", "provenance.json"} <= set(archive.namelist())
        provenance = json.loads(archive.read("provenance.json"))
        assert {entry["installed"] for entry in provenance["installed_files"]} == expected
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    subprocess.run(["uv", "pip", "install", "--no-deps", "--target", str(workspace / "typings"), str(wheel)], check=True)
    config = {
        "include": ["smoke.py"],
        "stubPath": "typings",
        "pythonVersion": "3.9",
        "typeCheckingMode": "strict",
        "reportMissingModuleSource": "none",
    }
    (workspace / "pyrightconfig.json").write_text(json.dumps(config))
    (workspace / "smoke.py").write_text(
        "from typing_extensions import assert_type\n"
        "import sample\nimport usample\nimport demo\nimport usb.device\n"
        "assert_type(sample.convert(1), str)\n"
        "assert_type(usample.convert(1), str)\n"
        "assert_type(demo.convert(1), str)\n"
        "assert_type(usb.device.convert(1), str)\n"
        "sample.convert('invalid')\n"
    )
    result = subprocess.run(
        [sys.executable, "-m", "pyright", "--outputjson", "--project", str(workspace / "pyrightconfig.json")],
        cwd=workspace,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1, result.stdout + result.stderr
    diagnostics = json.loads(result.stdout)["generalDiagnostics"]
    assert len(diagnostics) == 1, result.stdout
    assert diagnostics[0]["rule"] == "reportArgumentType"
    assert diagnostics[0]["range"]["start"]["line"] == 9


def test_built_wheel():
    package = ROOT / "publish/micropython-lib-stubs"
    if not (package / "dist").is_dir():
        pytest.skip("Run experiment/build_lib_stubs.py first")
    provenance = json.loads((package / "provenance.json").read_text())
    if "installed_files" not in provenance:
        pytest.skip("Existing output predates the experimental layout migration; rebuild in an isolated output directory")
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
    if not (ROOT / "repos/micropython-lib").is_dir() or not (ROOT / "repos/micropython").is_dir():
        pytest.skip("Local source checkouts are required")
    manifest = tmp_path / "library-stubs.py"
    manifest.write_text('require("xmltok")\n')
    package = tmp_path / "library-stubs"
    builder.build(ROOT, manifest, ROOT / "repos/micropython", ROOT / "repos/micropython-lib", package, [])
    (wheel,) = (package / "dist").glob("*.whl")
    target = tmp_path / "typings"
    board = ROOT / "publish/micropython-v1_29_0-rp2-stubs"
    builder.check_overlaps([board, package])
    subprocess.run(["uv", "pip", "install", "--target", str(target), str(board)], check=True)
    subprocess.run(["uv", "pip", "install", "--no-deps", "--target", str(target), str(wheel)], check=True)
    metadata = tomllib.loads((ROOT / "tests/quality_tests/_configs/pyproject.toml").read_text())
    metadata["tool"]["pyright"]["include"] = ["smoke.py"]
    (tmp_path / "pyproject.toml").write_text(builder.tomli_w.dumps({"tool": {"pyright": metadata["tool"]["pyright"]}}))
    (tmp_path / "smoke.py").write_text("import xmltok\nfrom machine import Pin\npin = Pin(0)\ntokens = xmltok.tokenize(None)\n")
    subprocess.run([sys.executable, "-m", "pyright", "--project", str(tmp_path / "pyproject.toml")], check=True)


@pytest.mark.parametrize(
    "manifest_name,valid,invalid",
    [
        (
            "micropython-lib-stubs",
            "import xmltok\nimport usb.device\nfrom aioble import core\n"
            "assert_type(xmltok.TEXT, str)\nassert_type(core.log_error(), None)\n",
            "xmltok.XMLTokenizer()\n",
        ),
        (
            "micropython-ecosys-stubs",
            "from cbor2 import CBOREncoder\nassert_type(CBOREncoder(None).encode(None), None)\n",
            "CBOREncoder()\n",
        ),
        (
            "micropython-stdlib-extra-stubs",
            'import mip\nassert_type(mip.install("package"), None)\n',
            "mip.install()\n",
        ),
        (
            "micropython-unix-ffi-stubs",
            "import ffilib\nassert_type(ffilib.bitness, int)\n",
            "ffilib.open()\n",
        ),
    ],
)
def test_manifest_wheel_nonstdlib_pyright(tmp_path: Path, manifest_name: str, valid: str, invalid: str):
    mpy = ROOT / "repos/micropython"
    lib = ROOT / "repos/micropython-lib"
    if not mpy.is_dir() or not lib.is_dir():
        pytest.skip("Local source checkouts are required")
    package = tmp_path / "package"
    builder.build(ROOT, ROOT / "experiment/package_manifests" / f"{manifest_name}.py", mpy, lib, package, [])
    (wheel,) = (package / "dist").glob("*.whl")
    provenance = json.loads((package / "provenance.json").read_text())
    expected = {entry["installed"] for entry in provenance["installed_files"]}
    with zipfile.ZipFile(wheel) as archive:
        names = set(archive.namelist())
        assert {name for name in names if name.endswith(".pyi")} == expected
        assert all(Path(name).parts[0].endswith("-stubs") for name in expected)
        assert not any(name.endswith(".py") for name in names)
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    target = workspace / "typings"
    subprocess.run(
        [
            "uv",
            "pip",
            "install",
            "--no-deps",
            "--target",
            str(target),
            str(ROOT / "publish/micropython-stdlib-stubs"),
            str(wheel),
        ],
        check=True,
    )
    metadata = tomllib.loads((ROOT / "tests/quality_tests/_configs/pyproject.toml").read_text())
    metadata["tool"]["pyright"]["include"] = ["smoke.py"]
    (workspace / "pyproject.toml").write_text(builder.tomli_w.dumps({"tool": {"pyright": metadata["tool"]["pyright"]}}))
    (workspace / "smoke.py").write_text("from typing_extensions import assert_type\n" + valid + invalid)
    result = subprocess.run(
        [sys.executable, "-m", "pyright", "--outputjson", "--project", str(workspace / "pyproject.toml")],
        cwd=workspace,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1, result.stdout + result.stderr
    diagnostics = json.loads(result.stdout)["generalDiagnostics"]
    assert len(diagnostics) == 1, result.stdout
    assert diagnostics[0]["rule"] == "reportCallIssue"
    assert diagnostics[0]["range"]["start"]["line"] == len(valid.splitlines()) + 1
