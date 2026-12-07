from __future__ import annotations

import os
import subprocess
import sys
import tarfile
import zipfile
from email.parser import Parser
from pathlib import Path

import pytest
from packaging.requirements import Requirement

__version__ = pytest.importorskip("mpstubs", reason="Install tools/mpstubs to run the artifact tests").__version__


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
    with zipfile.ZipFile(distributions / f"mpstubs-{__version__}-py3-none-any.whl") as wheel:
        names = wheel.namelist()
        assert {name for name in names if name.startswith("mpstubs/")} == {
            "mpstubs/__init__.py",
            "mpstubs/__main__.py",
            "mpstubs/cli.py",
        }
        assert all(name.startswith(("mpstubs/", f"mpstubs-{__version__}.dist-info/")) for name in names)
        assert any(name.endswith("/licenses/LICENSE.md") for name in names)
        metadata = Parser().parsestr(wheel.read(f"mpstubs-{__version__}.dist-info/METADATA").decode())
        assert metadata["Name"] == "mpstubs"
        assert metadata["Version"] == __version__
        assert metadata["Requires-Python"] == ">=3.9"
        assert {Requirement(value) for value in metadata.get_all("Requires-Dist", [])} == {
            Requirement("questionary"),
            Requirement("tomli; python_version < '3.11'"),
        }

    with tarfile.open(distributions / f"mpstubs-{__version__}.tar.gz") as sdist:
        paths = {str(Path(name).relative_to(f"mpstubs-{__version__}")) for name in sdist.getnames()}
        assert paths == {
            ".gitignore",
            "src/mpstubs/__init__.py",
            "src/mpstubs/__main__.py",
            "src/mpstubs/cli.py",
            "pyproject.toml",
            "README.md",
            "LICENSE.md",
            "PKG-INFO",
        }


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
