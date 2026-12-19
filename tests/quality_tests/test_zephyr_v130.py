"""Isolated consumers of the hand-maintained Zephyr reference, not firmware output."""

from __future__ import annotations

import ast
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

import pytest

REFERENCE = Path(__file__).resolve().parents[2] / "reference"

VALID = """\
from typing_extensions import assert_type
from framebuf import FrameBuffer
from machine.I2C import I2C
from machine.SPI import SPI
from machine.UART import UART
from machine.Pin import Pin
from zephyr import Display, PinCtrl, PinMux, Regulator, DiskAccess, FlashArea

mux = PinMux("UART_TX")
encoded = PinMux(1, 2)
assert_type(int(encoded), int)
assert_type(encoded.pin(), int)
assert_type(encoded.function(), int)
pin = PinCtrl(func=mux, mode=Pin.OUT, pull=None, drive=1000, schmitt=True, slew=1)
assert_type(pin.pinmux(), PinMux)
assert_type(PinCtrl.MUXES, tuple[PinMux, ...])
I2C("i2c0", scl=pin, sda=None)
I2C(id=("i2c", 0), sda=pin)
SPI("spi0", sck=pin, mosi=None, miso=pin, cs=pin)
SPI(id=("spi", 0), cs=None)
uart = UART("uart0", tx=pin, rx=None, cts=pin, rts=None)
uart.init(tx=None, rx=pin, cts=None, rts=pin)
I2C(0, scl=Pin(1), sda=Pin(2))
I2C(0, freq=100000)
SPI(0, sck=Pin(1))
UART(0, tx=Pin(1))
display = Display(0)
Display("ssd1306")
assert_type(display.write(bytearray(8), 0, 0, 8, 1), int)
assert_type(display.rgb(255, 0, 0), int)
assert_type(display.capabilities(), tuple[int, int, tuple[int, ...], int, int, tuple[str, ...], int])
assert_type(display.format(), int)
assert_type(display.format(Display.FORMAT_RGB_565), int)
assert_type(display.orientation(Display.ORIENTATION_90), int)
assert_type(display.blanking(True), None)
assert_type(display.clear(), None)
assert_type(display.set_brightness(255), None)
assert_type(display.set_contrast(128), None)
fb = display.as_framebuf()
nominal: FrameBuffer = fb
fb.fill(0)
fb.pixel(0, 0, 1)
fb.blit(nominal, 0, 0)
assert_type(fb.show(), None)
assert_type(fb.display, Display)
reg = Regulator("vdd")
Regulator(("regulator", 0))
assert_type(reg.active(), bool)
assert_type(reg.active(True), None)
assert_type(reg.voltage(), int)
assert_type(reg.voltage(3300000), None)
assert_type(reg.voltage(1800000, 3300000), None)
assert_type(reg.current_limit(), int)
assert_type(reg.current_limit(100000), None)
assert_type(reg.current_limit(100000, 200000), None)
assert_type(reg.list_voltages(), list[int])
assert_type(reg.list_current_limits(), list[int])
assert_type(reg.active_discharge(), bool)
assert_type(reg.active_discharge(False), None)
"""

INVALID = [
    "from zephyr import framebuf_display",
    "from zephyr import _DisplayFrameBuffer",
    "Display(id=0)",
    "Display(0).write(buf=b'pixels')",
    "Display(0).rgb(1, 2)",
    "Display(0).format(None)",
    "Display(0).as_framebuf().show(1)",
    "PinMux(func='UART_TX')",
    "PinMux('UART_TX', 2)",
    "PinCtrl()",
    "PinCtrl('UART_TX', drive='fast')",
    "PinCtrl('UART_TX').pinmux().pin(1)",
    "Regulator(0)",
    "Regulator('vdd').voltage(None)",
    "Regulator('vdd').voltage(min_uv=3300000)",
    "Regulator('vdd').current_limit(1, 2, 3)",
    "SPI('spi0', cs=PinMux('SPI_CS'))",
    "I2C('i2c0', scl=PinCtrl('I2C_SCL'), sda=Pin(1))",
    "UART('uart0', tx=PinCtrl('UART_TX'), invert=1)",
]


@pytest.fixture
def reference_workspace(tmp_path: Path) -> Path:
    typings = tmp_path / "typings"
    for package in ("machine", "zephyr", "framebuf"):
        shutil.copytree(REFERENCE / "micropython" / package, typings / package)
    shutil.copytree(REFERENCE / "_mpy_shed", typings / "_mpy_shed")
    (tmp_path / "pyrightconfig.json").write_text(
        json.dumps(
            {
                "include": ["consumer.py"],
                "stubPath": "typings",
                "typeCheckingMode": "standard",
                "reportMissingModuleSource": False,
                "pythonVersion": "3.10",
            }
        ),
        encoding="utf-8",
    )
    (tmp_path / "mypy.ini").write_text("[mypy]\nfollow_imports_for_stubs = True\n", encoding="utf-8")
    return tmp_path


def _check(workspace: Path, checker: str) -> subprocess.CompletedProcess[str]:
    environment = dict(os.environ, MYPYPATH=str(workspace / "typings"))
    command = [sys.executable, "-m", checker]
    if checker == "pyright":
        command += ["--outputjson", "--project", str(workspace)]
    else:
        command += [
            "--strict",
            "--python-version=3.10",
            "--no-incremental",
            "--cache-dir",
            str(workspace / ".mypy_cache"),
            "--no-error-summary",
            "--show-error-codes",
            "--follow-imports=silent",
            "--no-site-packages",
            "--config-file",
            str(workspace / "mypy.ini"),
            "consumer.py",
        ]
    return subprocess.run(command, cwd=workspace, env=environment, capture_output=True, text=True, timeout=120)


@pytest.mark.parametrize("checker", ["pyright", "mypy"])
def test_zephyr_reference_valid(reference_workspace: Path, checker: str) -> None:
    (reference_workspace / "consumer.py").write_text(VALID, encoding="utf-8")
    result = _check(reference_workspace, checker)
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize("checker", ["pyright", "mypy"])
def test_zephyr_reference_invalid(reference_workspace: Path, checker: str) -> None:
    header = (
        "from machine.I2C import I2C\nfrom machine.SPI import SPI\n"
        "from machine.UART import UART\nfrom machine.Pin import Pin\n"
        "from zephyr import Display, PinCtrl, PinMux, Regulator\n"
    )
    (reference_workspace / "consumer.py").write_text(header + "\n".join(INVALID) + "\n", encoding="utf-8")
    result = _check(reference_workspace, checker)
    assert result.returncode == 1, result.stdout + result.stderr
    if checker == "pyright":
        errors = {
            entry["range"]["start"]["line"] + 1 for entry in json.loads(result.stdout)["generalDiagnostics"] if entry["severity"] == "error"
        }
    else:
        errors = {int(line) for line in re.findall(r"consumer\.py:(\d+): error:", result.stdout)}
    first_line = len(header.splitlines()) + 1
    assert errors == set(range(first_line, len(INVALID) + first_line)), result.stdout + result.stderr


@pytest.mark.parametrize("name", ["I2C", "SPI", "UART"])
def test_zephyr_bus_overloads_enrich_generated_placeholders(name: str) -> None:
    cst = pytest.importorskip("libcst")
    from libcst.codemod import CodemodContext
    from stubber.codemod.merge_docstub import MergeCommand

    reference = REFERENCE / "micropython" / "machine" / f"{name}.pyi"
    placeholder = cst.parse_module(f"class {name}:\n    def __init__(self, *args, **kwargs): ...\n")
    result = MergeCommand(CodemodContext(), docstub_file=reference, copy_params=True).transform_module(placeholder)
    tree = ast.parse(result.code)
    bus = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == name)
    zephyr = [
        method
        for method in bus.body
        if isinstance(method, ast.FunctionDef)
        and any(
            isinstance(decorator, ast.Call)
            and any(
                keyword.arg == "port" and isinstance(keyword.value, ast.Constant) and keyword.value.value == "zephyr"
                for keyword in decorator.keywords
            )
            for decorator in method.decorator_list
        )
    ]
    assert zephyr, result.code
    assert any("PinCtrl" in ast.unparse(method) for method in zephyr)
    assert "from zephyr import PinCtrl" in result.code
    # Metadata is preserved, not enforced: the merger has no port/macro selector.
    ordinary = [method for method in bus.body if isinstance(method, ast.FunctionDef) and method not in zephyr]
    assert ordinary, result.code
    if name == "I2C":
        for method in ordinary:
            for parameter in method.args.kwonlyargs:
                if parameter.arg in ("scl", "sda"):
                    assert ast.unparse(parameter.annotation) == "_PinLike"


def test_zephyr_flattened_enrichment_retains_classes_and_nominal_framebuffer() -> None:
    cst = pytest.importorskip("libcst")
    from libcst.codemod import CodemodContext
    from stubber.codemod.merge_docstub import MergeCommand

    root = REFERENCE / "micropython" / "zephyr"
    source = (
        "class Display:\n    def as_framebuf(self, *args, **kwargs): ...\n"
        "class PinCtrl:\n    def __init__(self, *args, **kwargs): ...\n"
        "class PinMux:\n    def __init__(self, *args, **kwargs): ...\n"
        "class Regulator:\n    def __init__(self, *args, **kwargs): ...\n"
    )
    result = MergeCommand(
        CodemodContext(),
        docstub_file=[root / f"{name}.pyi" for name in ("__init__", "Display", "PinCtrl", "PinMux", "Regulator")],
        copy_params=True,
    ).transform_module(cst.parse_module(source))
    tree = ast.parse(result.code)
    classes = {node.name: node for node in tree.body if isinstance(node, ast.ClassDef)}
    assert {"Display", "PinCtrl", "PinMux", "Regulator", "_DisplayFrameBuffer"} <= classes.keys(), result.code
    helper = classes["_DisplayFrameBuffer"]
    assert [ast.unparse(base) for base in helper.bases] == ["FrameBuffer"]
    assert any(isinstance(method, ast.FunctionDef) and method.name == "show" for method in helper.body)
    display = classes["Display"]
    framebuf = next(method for method in display.body if isinstance(method, ast.FunctionDef) and method.name == "as_framebuf")
    assert ast.unparse(framebuf.returns) == "_DisplayFrameBuffer"
