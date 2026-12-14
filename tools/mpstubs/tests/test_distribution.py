from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tarfile
import zipfile
from email.parser import Parser
from pathlib import Path

import pytest
from packaging.requirements import Requirement

__version__ = pytest.importorskip("mpstubs", reason="Install tools/mpstubs to run the artifact tests").__version__


def test_uvx_rebuilds_local_package_after_source_change(tmp_path: Path):
    source = Path(__file__).resolve().parents[1]
    repo = tmp_path / "repo"
    project = repo / "tools" / "mpstubs"
    project.mkdir(parents=True)
    for name in ("pyproject.toml", "README.md", "LICENSE.md", "hatch_build.py"):
        shutil.copy2(source / name, project / name)
    shutil.copytree(source / "src", project / "src")
    (repo / "data").mkdir()
    metadata = repo / "data" / "stub-packages.json"
    shutil.copy2(source.parents[1] / "data" / "stub-packages.json", metadata)
    command = ["uvx", "--offline", "--from", str(project), "mpstubs", "--help"]
    before = subprocess.run(command, cwd=tmp_path, check=True, capture_output=True, text=True)
    assert "Set up MicroPython stubs in a local project." in before.stdout

    cli = project / "src" / "mpstubs" / "cli.py"
    text = cli.read_text(encoding="utf-8")
    cli.write_text(text.replace("Set up MicroPython stubs in a local project.", "Updated local CLI."), encoding="utf-8")

    after = subprocess.run(command, cwd=tmp_path, check=True, capture_output=True, text=True)
    assert "Updated local CLI." in after.stdout

    resource = project / "src" / "mpstubs" / "data" / "pyproject.toml"
    resource_command = [
        "uvx",
        "--offline",
        "--from",
        str(project),
        "python",
        "-c",
        "from mpstubs.cli import _load_pyproject_template; print('# updated resource' in _load_pyproject_template())",
    ]
    resource_env = {**os.environ, "PYTHONIOENCODING": "cp1252"}
    before_resource = subprocess.run(resource_command, cwd=tmp_path, check=True, capture_output=True, text=True, env=resource_env)
    assert before_resource.stdout.strip() == "False"
    with resource.open("a", encoding="utf-8") as file:
        file.write("\n# updated resource\n")
    after_resource = subprocess.run(resource_command, cwd=tmp_path, check=True, capture_output=True, text=True, env=resource_env)
    assert after_resource.stdout.strip() == "True"

    for name in ("main.py", "runme.sh", "runme.ps1"):
        scaffold = project / "src" / "mpstubs" / "scaffold" / name
        scaffold_command = [
            "uvx",
            "--offline",
            "--from",
            str(project),
            "python",
            "-c",
            f"from importlib.resources import files; print('# updated scaffold' in files('mpstubs').joinpath('scaffold', '{name}').read_text(encoding='utf-8'))",
        ]
        before_scaffold = subprocess.run(scaffold_command, cwd=tmp_path, check=True, capture_output=True, text=True)
        assert before_scaffold.stdout.strip() == "False"
        with scaffold.open("a", encoding="utf-8") as file:
            file.write("\n# updated scaffold\n")
        after_scaffold = subprocess.run(scaffold_command, cwd=tmp_path, check=True, capture_output=True, text=True)
        assert after_scaffold.stdout.strip() == "True"

    metadata_command = [
        "uvx",
        "--offline",
        "--from",
        str(project),
        "python",
        "-c",
        "from mpstubs.cli import _load_stub_packages; print(_load_stub_packages()[0].package)",
    ]
    before_metadata = subprocess.run(metadata_command, cwd=tmp_path, check=True, capture_output=True, text=True)
    original_name = before_metadata.stdout.strip()
    assert original_name
    metadata.write_text(metadata.read_text(encoding="utf-8").replace(original_name, "test-updated-stubs"), encoding="utf-8")
    after_metadata = subprocess.run(metadata_command, cwd=tmp_path, check=True, capture_output=True, text=True)
    assert after_metadata.stdout.strip() == "test-updated-stubs"

    metadata.unlink()
    missing = subprocess.run(
        ["uv", "build", "--offline", "--wheel", "--project", str(project), "--out-dir", str(tmp_path / "dist")],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )
    assert missing.returncode != 0
    assert "Stub package metadata not found" in missing.stderr


@pytest.fixture
def distributions() -> Path:
    directory = os.environ.get("MPSTUBS_DIST")
    if not directory:
        pytest.skip("Set MPSTUBS_DIST to test built distributions")
    path = Path(directory).resolve()
    assert sorted(p.name for p in path.iterdir() if p.name != ".gitignore") == [
        f"mpstubs-{__version__}-py3-none-any.whl",
        f"mpstubs-{__version__}.tar.gz",
    ]
    return path


def test_distribution_contents_and_metadata(distributions: Path):
    repo_metadata = (Path(__file__).resolve().parents[3] / "data" / "stub-packages.json").read_bytes()
    scaffold = Path(__file__).resolve().parents[1] / "src" / "mpstubs" / "scaffold"
    with zipfile.ZipFile(distributions / f"mpstubs-{__version__}-py3-none-any.whl") as wheel:
        names = wheel.namelist()
        assert {name for name in names if name.startswith("mpstubs/")} == {
            "mpstubs/__init__.py",
            "mpstubs/__main__.py",
            "mpstubs/cli.py",
            "mpstubs/ui.py",
            "mpstubs/data/pyproject.toml",
            "mpstubs/data/stub-packages.json",
            "mpstubs/scaffold/main.py",
            "mpstubs/scaffold/runme.sh",
            "mpstubs/scaffold/runme.ps1",
        }
        assert all(name.startswith(("mpstubs/", f"mpstubs-{__version__}.dist-info/")) for name in names)
        assert any(name.endswith("/licenses/LICENSE.md") for name in names)
        assert wheel.read("mpstubs/data/stub-packages.json") == repo_metadata
        for name in ("main.py", "runme.sh", "runme.ps1"):
            assert wheel.read(f"mpstubs/scaffold/{name}") == (scaffold / name).read_bytes()
        metadata = Parser().parsestr(wheel.read(f"mpstubs-{__version__}.dist-info/METADATA").decode())
        assert metadata["Name"] == "mpstubs"
        assert metadata["Version"] == __version__
        assert metadata["Requires-Python"] == ">=3.9"
        assert {Requirement(value) for value in metadata.get_all("Requires-Dist", [])} == {
            Requirement("textual>=8.2,<9"),
            Requirement("tomli; python_version < '3.11'"),
        }

    with tarfile.open(distributions / f"mpstubs-{__version__}.tar.gz") as sdist:
        paths = {str(Path(name).relative_to(f"mpstubs-{__version__}")) for name in sdist.getnames()}
        assert paths == {
            ".gitignore",
            "src/mpstubs/__init__.py",
            "src/mpstubs/__main__.py",
            "src/mpstubs/cli.py",
            "src/mpstubs/ui.py",
            "src/mpstubs/data/pyproject.toml",
            "src/mpstubs/scaffold/main.py",
            "src/mpstubs/scaffold/runme.sh",
            "src/mpstubs/scaffold/runme.ps1",
            "data/stub-packages.json",
            "hatch_build.py",
            "pyproject.toml",
            "README.md",
            "LICENSE.md",
            "PKG-INFO",
        }
        source = sdist.extractfile(f"mpstubs-{__version__}/data/stub-packages.json")
        assert source is not None
        assert source.read() == repo_metadata
        for name in ("main.py", "runme.sh", "runme.ps1"):
            template = sdist.extractfile(f"mpstubs-{__version__}/src/mpstubs/scaffold/{name}")
            assert template is not None
            assert template.read() == (scaffold / name).read_bytes()


@pytest.mark.parametrize("suffix", ["-py3-none-any.whl", ".tar.gz"])
def test_distribution_installs_outside_checkout(distributions: Path, tmp_path: Path, suffix: str):
    environment = tmp_path / "venv"
    subprocess.run(["uv", "venv", "--python", sys.executable, str(environment)], check=True)
    scripts = environment / ("Scripts" if sys.platform == "win32" else "bin")
    python = scripts / ("python.exe" if sys.platform == "win32" else "python")
    command = scripts / ("mpstubs.exe" if sys.platform == "win32" else "mpstubs")
    subprocess.run(
        ["uv", "pip", "install", "--python", str(python), str(distributions / f"mpstubs-{__version__}{suffix}")],
        check=True,
    )
    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    for entrypoint in ([str(command)], [str(python), "-m", "mpstubs"]):
        result = subprocess.run([*entrypoint, "--help"], cwd=tmp_path, env=env, check=False, capture_output=True, text=True)
        assert result.returncode == 0, result.stderr
        assert "usage: mpstubs" in result.stdout
    result = subprocess.run(
        [str(python), "-c", "import mpstubs; print(mpstubs.__file__)"],
        cwd=tmp_path,
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )
    assert Path(result.stdout.strip()).is_relative_to(environment)
    probe = """
import socket
import sys
from pathlib import Path
from mpstubs import cli

def reject_network(*args, **kwargs):
    raise AssertionError("Bundled setup must not access the network")

socket.socket.connect = reject_network
cli.install_stubs = lambda package, target: None
checkers = cli.available_type_checkers(cli.extract_tool_sections(cli._load_pyproject_template()))
assert {"pyrefly", "zuban"}.issubset(checkers)
for checker in ("pyrefly", "zuban"):
    project = Path.cwd() / checker
    assert cli.main([
        str(project),
        "--package", "micropython-esp32-esp32_generic_c6-stubs",
        "--version", "1.28.0.*",
        "--type-checker", checker,
        "--update-gitignore", "never",
    ]) == 0
    assert (project / "src" / "lib").is_dir()
    assert (project / "src" / "main.py").is_file()
    script = "runme.ps1" if sys.platform == "win32" else "runme.sh"
    other = "runme.sh" if sys.platform == "win32" else "runme.ps1"
    assert (project / script).is_file()
    assert not (project / other).exists()
"""
    subprocess.run([str(python), "-c", probe], cwd=tmp_path, env=env, check=True, capture_output=True, text=True)
