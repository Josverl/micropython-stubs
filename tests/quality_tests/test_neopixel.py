import shutil
from pathlib import Path

import pytest
from typecheck import invoke_typechecker

CONSUMER = """\
from machine.Pin import Pin
from neopixel import NeoPixel

pin = Pin(0)
NeoPixel(pin, 2, timing=0)
NeoPixel(pin, 2, 4, (350, 900, 700, 550))
NeoPixel(pin, 2, timing=(350, 900, 700, 550))
NeoPixel(pin=pin, n=2)
NeoPixel(pin=pin, n=2, timing=(350, 900, 700, 550))
NeoPixel(pin, 2, timing=(350, 900, 700))  # error
NeoPixel(pin, 2, timing=(350, 900, 700, "550"))  # error
NeoPixel(pin, 2, timing="slow")  # error
"""


@pytest.mark.parametrize("checker", ["pyright", "mypy"])
def test_reference_neopixel_timing(tmp_path: Path, pytestconfig: pytest.Config, checker: str) -> None:
    reference = pytestconfig.rootpath / "reference"
    typings = tmp_path / "typings"
    for module in ("machine", "neopixel"):
        shutil.copytree(reference / "micropython" / module, typings / module)
    shutil.copytree(reference / "_mpy_shed", typings / "_mpy_shed")
    (tmp_path / "consumer.py").write_text(CONSUMER, encoding="utf-8")
    (tmp_path / "pyproject.toml").write_text(
        '[tool.pyright]\ninclude = ["consumer.py"]\nstubPath = "typings"\npythonVersion = "3.9"\n'
        '[tool.mypy]\nmypy_path = "typings"\nexclude = ["typings"]\nfollow_imports = "silent"\nfollow_imports_for_stubs = true\n',
        encoding="utf-8",
    )

    result = invoke_typechecker(tmp_path, "v1.29.0", linter=checker)
    errors = [d for d in result["generalDiagnostics"] if d["severity"] == "error"]
    expected_lines = [line for line, text in enumerate(CONSUMER.splitlines()) if text.endswith("# error")]
    assert sorted((Path(d["file"]).name, d["range"]["start"]["line"]) for d in errors) == [
        ("consumer.py", line) for line in expected_lines
    ], errors
