"""Check v1.30 native API contracts without installing generated packages."""

import ast
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

CONSUMER = """\
from typing import Any, Coroutine, Generator, Optional
from typing_extensions import assert_type
from micropython import buf_contains_ptrs
from esp32 import RMTRX, bt_controller_mem_release
from rp2 import asm_pio, PIOASMEmit
from network import HaLow, WLAN, LAN
from network import WIZNET5K
from machine.I2S import I2S
from machine.Pin import Pin
from machine.SPI import SPI
from jsffi import JsProxy, run_sync, can_run_sync
from errno import EBUSY
import binascii
import gzip
import json
import os
import vfs
import zlib

@asm_pio(origin=0)
def program() -> None:
    pass

def check(
    nic: WLAN,
    js: JsProxy,
    aw: Coroutine[Any, Any, int],
    gen: Generator[None, None, str],
    block: vfs.AbstractBlockDev,
    spi: SPI,
    cs: Pin,
    rst: Pin,
    intn: Pin,
    stream: Any,
    lfs1: vfs.VfsLfs1,
    lfs2: vfs.VfsLfs2,
) -> None:
    assert_type(buf_contains_ptrs(b"read-only"), None)
    buf_contains_ptrs(bytearray(16))
    buf_contains_ptrs(memoryview(b"read-only"))
    assert_type(bt_controller_mem_release(), None)
    receiver = RMTRX(pin=4, min_ns=100, max_ns=10000, resolution_hz=1000000)
    assert_type(receiver.active(), bool)
    assert_type(receiver.active(True), bool)
    assert_type(receiver.get_data(), Optional[list[int]])
    receiver.deinit()
    PIOASMEmit(origin=-1)
    assert_type(run_sync(aw), int)
    assert_type(run_sync(gen), str)
    run_sync(js)
    assert_type(can_run_sync(), bool)
    assert_type(EBUSY, int)
    gzip.open("file.gz", mode="rb")
    gzip.open("file.gz", "rb")
    zlib.compress(b"data", wbits=9)
    zlib.decompress(b"data", wbits=9)
    zlib.decompress(b"data", 9)
    json.dumps({"key": "value"}, separators=(",", ":"))
    json.dump({"key": "value"}, stream, separators=(",", ":"))
    binascii.b2a_base64(b"data", False)
    binascii.b2a_base64(b"data", newline=False)
    vfs.VfsLfs1.__init__(lfs1, block, readsize=64, progsize=64, lookahead=32)
    vfs.VfsLfs1.mkfs(block, readsize=64, progsize=64, lookahead=32)
    vfs.VfsLfs2.__init__(lfs2, block, readsize=64, progsize=64, lookahead=32, mtime=False)
    vfs.VfsLfs2.mkfs(block, readsize=64, progsize=64, lookahead=32)
    os.VfsLfs1(block, readsize=64, progsize=64, lookahead=32)
    os.VfsLfs2(block, readsize=64, progsize=64, lookahead=32, mtime=False)
    vfs.mount(block, "/")
    os.mount(block, "/", readonly=True)
    WIZNET5K()
    WIZNET5K(spi, cs, rst)
    WIZNET5K(spi, cs, rst, intn)
    nic.connect("personal", "key")
    nic.connect("enterprise", min_sec=WLAN.SEC_WPA2_ENT, eap_method=WLAN.EAP_PEAP,
                username=b"user", password="secret", identity="id", ca_cert=b"cert")
    nic.connect(b"enterprise", None, min_sec=WLAN.SEC_WPA3_ENT,
                eap_method=WLAN.EAP_TLS, client_cert=b"cert", private_key=b"key",
                private_key_password="secret", disable_time_check=True,
                band_mode=WLAN.BAND_MODE_AUTO, pmf_req=True)
    LAN()
    LAN(0, phy_type=1, phy_addr=0, mdc=23, mdio=18, power=None)
    audio = I2S(0, sck=None, ws=None, sd=None, mode=I2S.TX, bits=16,
                format=I2S.MONO, rate=44100, ibuf=1024)
    audio.init(sck=None, ws=13, sd=12, mode=I2S.TX, bits=16,
               format=I2S.MONO, rate=44100, ibuf=1024)
    radio = HaLow(interface=HaLow.IF_STA, phy=HaLow.MORSE_MICRO)
    radio.connect(ssid="network", key="secret", security=HaLow.SEC_SAE)
    radio.active(True)
    assert_type(radio.active(), bool)
    assert_type(radio.status(), int)
    assert_type(radio.status("bssid"), bytes)
    assert_type(radio.status("duty_cycle"), tuple[int, int, int, int])
    assert_type(radio.status("rates"), list[tuple[int, int, int, int, int]])
    assert_type(radio.scan(), list[tuple[bytes, bytes, int, int, int, int]])
    assert_type(radio.config("version"), tuple[str, str, str])
    assert_type(radio.config("pm"), int)
    assert_type(radio.config("ampdu"), bool)
    radio.config(pm=HaLow.PM_POWERSAVE, twt=(10000, 1000), health_check=[1, 2])
    assert_type(radio.ifconfig(), tuple[str, str, str, str])
    radio.ifconfig(("192.0.2.1", "255.255.255.0", "192.0.2.2", "192.0.2.3"))
    radio.ipconfig(dhcp4=True)
    assert_type(radio.ipconfig("addr4"), tuple[str, str])
    radio.send_ethernet(b"frame")
    assert_type(radio.ioctl(None, bytearray(32)), int)
    radio.ioctl(bytearray(32))

    buf_contains_ptrs(buf=b"buffer")  # error
    buf_contains_ptrs(123)  # error
    bt_controller_mem_release(True)  # error
    RMTRX(pin=4)  # error
    RMTRX(4, min_ns=100, max_ns=10000, resolution_hz=1000000)  # error
    receiver.active(value=True)  # error
    receiver.get_data(1)  # error
    asm_pio(origin="zero")  # error
    PIOASMEmit(origin="zero")  # error
    run_sync(awaitable=aw)  # error
    run_sync(123)  # error
    can_run_sync(1)  # error
    nic.connect(ssid="network")  # error
    nic.connect("network", eap_method="PEAP")  # error
    nic.connect("network", unsupported=True)  # error
    radio.connect()  # error
    radio.connect("network", None, HaLow.SEC_SAE)  # error
    radio.status("unknown")  # error
    radio.config(ssid="read-only")  # error
    radio.config("pm", pm=0)  # error
    radio.ioctl(None, 123)  # error
    gzip.open(filename="file.gz")  # error
    zlib.compress(data=b"data")  # error
    zlib.decompress(data=b"data")  # error
    json.dumps(obj={})  # error
    json.dumps({}, (",", ":"))  # error
    json.dump({}, stream, (",", ":"))  # error
    json.dump(obj={}, stream=stream)  # error
    binascii.b2a_base64(data=b"data")  # error
    binascii.b2a_base64(b"data", False, False)  # error
    vfs.VfsLfs1.__init__(lfs1, block_dev=block)  # error
    vfs.VfsLfs1.__init__(lfs1, block, 64)  # error
    vfs.VfsLfs1.mkfs(block, 64)  # error
    os.VfsLfs1(block, 64)  # error
    os.VfsLfs2(block, 64)  # error
    vfs.VfsLfs2.__init__(lfs2, block, mtime=False, readsize=64)
    vfs.VfsLfs2.mkfs(block, lookahead=64)
    vfs.mount(fsobj=block, mount_point="/")  # error
    vfs.mount(block, "/", False)  # error
    os.mount(fsobj=block, mount_point="/")  # error
    WIZNET5K(spi=spi, pin_cs=cs, pin_rst=rst)  # error
    WIZNET5K(spi, cs)  # error
"""

SEEDS = {
    "micropython": "def buf_contains_ptrs(*args, **kwargs): ...\n",
    "jsffi": ("class JsProxy: ...\ndef run_sync(*args, **kwargs): ...\ndef can_run_sync(*args, **kwargs): ...\n"),
    "esp32": (
        "def bt_controller_mem_release(*args, **kwargs): ...\n"
        "class RMTRX:\n"
        "    def __init__(self, *args, **kwargs): ...\n"
        "    def active(self, *args, **kwargs): ...\n"
        "    def get_data(self, *args, **kwargs): ...\n"
        "    def deinit(self, *args, **kwargs): ...\n"
    ),
    "network": (
        "class HaLow:\n"
        "    IF_STA: int\n"
        "    MORSE_MICRO: int\n"
        "    SEC_SAE: int\n"
        "    PM_POWERSAVE: int\n"
        "    def __init__(self, *args, **kwargs): ...\n"
        "    def active(self, *args, **kwargs): ...\n"
        "    def connect(self, *args, **kwargs): ...\n"
        "    def disconnect(self, *args, **kwargs): ...\n"
        "    def deinit(self, *args, **kwargs): ...\n"
        "    def isconnected(self, *args, **kwargs): ...\n"
        "    def scan(self, *args, **kwargs): ...\n"
        "    def send_ethernet(self, *args, **kwargs): ...\n"
        "    def ioctl(self, *args, **kwargs): ...\n"
        "    def status(self, *args, **kwargs): ...\n"
        "    def ifconfig(self, *args, **kwargs): ...\n"
        "    def ipconfig(self, *args, **kwargs): ...\n"
        "    def config(self, *args, **kwargs): ...\n"
        "class WLAN:\n"
        "    SEC_WPA2_ENT: int\n"
        "    SEC_WPA3_ENT: int\n"
        "    EAP_PEAP: int\n"
        "    EAP_TLS: int\n"
        "    BAND_MODE_AUTO: int\n"
        "    def __init__(self, *args, **kwargs): ...\n"
        "    def connect(self, *args, **kwargs): ...\n"
        "class LAN:\n"
        "    def __init__(self, *args, **kwargs): ...\n"
        "class WIZNET5K:\n"
        "    def __init__(self, *args, **kwargs): ...\n"
    ),
}


@pytest.fixture(params=["reference", "enriched"])
def api_workspace(request: pytest.FixtureRequest, tmp_path: Path, pytestconfig: pytest.Config) -> Path:
    reference = pytestconfig.rootpath / "reference"
    typings = tmp_path / "typings"
    for module in (
        "esp32",
        "rp2",
        "vfs",
        "machine",
        "micropython",
        "network",
        "jsffi",
        "errno",
        "zephyr",
        "framebuf",
        "gzip",
        "zlib",
        "json",
        "binascii",
        "os",
    ):
        shutil.copytree(reference / "micropython" / module, typings / module)
    shutil.copytree(reference / "_mpy_shed", typings / "_mpy_shed")
    if request.param == "enriched":
        from stubber.codemod.enrich import enrich_file, source_target_candidates

        for module, seed in SEEDS.items():
            target = tmp_path / f"{module}.pyi"
            target.write_text(seed, encoding="utf-8")
            sources = sorted(match.source for match in source_target_candidates(reference / "micropython" / module, target))
            list(enrich_file(sources, target, write_back=True, copy_params=True, copy_returns=True))
            target.replace(typings / module / "__init__.pyi")
            if module == "network":
                for split in (typings / module).glob("*.pyi"):
                    if split.name != "__init__.pyi":
                        split.unlink()
        target = tmp_path / "rp2.pyi"
        shutil.copyfile(pytestconfig.rootpath / "stubs/micropython-v1_29_0-rp2-RPI_PICO/rp2.pyi", target)
        sources = sorted(match.source for match in source_target_candidates(reference / "micropython/rp2", target))
        list(enrich_file(sources, target, write_back=True, copy_params=True, copy_returns=True))
        target.replace(typings / "rp2/__init__.pyi")
        for split in ("DMA", "PIO", "StateMachine", "Flash"):
            (typings / "rp2" / f"{split}.pyi").unlink()
        target = tmp_path / "I2S.pyi"
        target.write_text(
            "class I2S:\n"
            "    TX: int\n"
            "    MONO: int\n"
            "    def __init__(self, *args, **kwargs): ...\n"
            "    def init(self, *args, **kwargs): ...\n",
            encoding="utf-8",
        )
        list(
            enrich_file(
                [reference / "micropython/machine/I2S.pyi"],
                target,
                write_back=True,
                copy_params=True,
                copy_returns=True,
            )
        )
        target.replace(typings / "machine/I2S.pyi")
    (tmp_path / "consumer.py").write_text(CONSUMER, encoding="utf-8")
    return tmp_path


@pytest.mark.parametrize("checker", ["pyright", "mypy"])
def test_v130_native_contracts(api_workspace: Path, checker: str, monkeypatch: pytest.MonkeyPatch) -> None:
    workspace = api_workspace
    if checker == "pyright":
        config = workspace / "pyrightconfig.json"
        config.write_text(
            json.dumps(
                {
                    "include": ["consumer.py"],
                    "stubPath": "typings",
                    "pythonVersion": "3.9",
                    "reportMissingModuleSource": "none",
                }
            ),
            encoding="utf-8",
        )
        args = ["--project", str(config), "--outputjson"]
    else:
        config = workspace / "mypy.ini"
        config.write_text(
            "[mypy]\nfollow_imports = silent\nfollow_imports_for_stubs = True\npython_version = 3.10\n",
            encoding="utf-8",
        )
        monkeypatch.setenv("MYPYPATH", str(workspace / "typings"))
        args = ["--config-file", str(config), "--no-incremental", "--cache-dir", str(workspace / ".mypy_cache"), "consumer.py"]
    result = subprocess.run([sys.executable, "-m", checker, *args], cwd=workspace, capture_output=True, text=True, timeout=120)
    assert result.returncode == 1, result.stdout + result.stderr
    if checker == "pyright":
        diagnostics = json.loads(result.stdout)["generalDiagnostics"]
        assert all(Path(d["file"]).name == "consumer.py" for d in diagnostics), result.stdout
        error_lines = {d["range"]["start"]["line"] + 1 for d in diagnostics}
    else:
        assert not result.stderr, result.stderr
        error_lines = {int(line) for line in re.findall(r"^consumer\.py:(\d+): error:", result.stdout, re.MULTILINE)}
    expected = {i for i, line in enumerate(CONSUMER.splitlines(), 1) if line.endswith("# error")}
    assert error_lines == expected, result.stdout


HSTX_CONSUMER = """\
from typing_extensions import assert_type
from rp2 import HSTX

def check() -> None:
    hstx = HSTX()
    assert_type(int(hstx), int)
    assert_type(hstx.pack_csr(enable=True, shift=4), int)
    assert_type(hstx.pack_bit(sel_p=1, inv=True), int)
    assert_type(hstx.pack_expand_shift(raw_shift=2), int)
    assert_type(hstx.pack_expand_tmds(l0_rot=2), int)
    assert_type(HSTX.unpack_csr(hstx.csr), dict[str, int])
    assert_type(HSTX.unpack_bit(hstx.bit[0]), dict[str, int])
    assert_type(hstx.tx_fifo(), int)
    hstx.bit[0] = hstx.pack_bit(clk=1)
    hstx.csr = hstx.pack_csr(default=0, enable=1)
    hstx.expand_shift = hstx.pack_expand_shift()
    hstx.expand_tmds = hstx.pack_expand_tmds()
    hstx.put(1)

    HSTX(1)  # error
    hstx.pack_csr(1)  # error
    hstx.pack_csr(default=None)  # error
    hstx.pack_csr(unknown=1)  # error
    HSTX.unpack_csr(value=0)  # error
    hstx.put(value=1)  # error
    hstx.bit = memoryview(bytearray(4))  # error
"""


@pytest.mark.parametrize("checker", ["pyright", "mypy"])
def test_hstx_reference_contracts(tmp_path: Path, pytestconfig: pytest.Config, monkeypatch: pytest.MonkeyPatch, checker: str) -> None:
    reference = pytestconfig.rootpath / "reference"
    typings = tmp_path / "typings"
    for module in ("esp32", "rp2", "vfs", "machine", "micropython", "network", "jsffi", "errno", "zephyr", "framebuf"):
        shutil.copytree(reference / "micropython" / module, typings / module)
    shutil.copytree(reference / "_mpy_shed", typings / "_mpy_shed")
    (tmp_path / "consumer.py").write_text(HSTX_CONSUMER, encoding="utf-8")

    if checker == "pyright":
        config = tmp_path / "pyrightconfig.json"
        config.write_text(
            json.dumps(
                {
                    "include": ["consumer.py"],
                    "stubPath": "typings",
                    "pythonVersion": "3.9",
                    "reportMissingModuleSource": "none",
                }
            ),
            encoding="utf-8",
        )
        args = ["--project", str(config), "--outputjson"]
    else:
        config = tmp_path / "mypy.ini"
        config.write_text(
            "[mypy]\nfollow_imports = silent\nfollow_imports_for_stubs = True\npython_version = 3.10\n",
            encoding="utf-8",
        )
        monkeypatch.setenv("MYPYPATH", str(typings))
        args = ["--config-file", str(config), "--no-incremental", "--cache-dir", str(tmp_path / ".mypy_cache"), "consumer.py"]
    result = subprocess.run([sys.executable, "-m", checker, *args], cwd=tmp_path, capture_output=True, text=True, timeout=120)
    assert result.returncode == 1, result.stdout + result.stderr
    if checker == "pyright":
        diagnostics = json.loads(result.stdout)["generalDiagnostics"]
        assert all(Path(d["file"]).name == "consumer.py" for d in diagnostics), result.stdout
        error_lines = {d["range"]["start"]["line"] + 1 for d in diagnostics}
    else:
        assert not result.stderr, result.stderr
        error_lines = {int(line) for line in re.findall(r"^consumer\.py:(\d+): error:", result.stdout, re.MULTILINE)}
    expected = {i for i, line in enumerate(HSTX_CONSUMER.splitlines(), 1) if line.endswith("# error")}
    assert error_lines == expected, result.stdout


def test_optional_esp32_exports_not_fabricated(tmp_path: Path, pytestconfig: pytest.Config) -> None:
    from stubber.codemod.enrich import enrich_file

    target = tmp_path / "esp32.pyi"
    target.write_text("def idf_heap_info(*args, **kwargs): ...\n", encoding="utf-8")
    list(
        enrich_file(
            [pytestconfig.rootpath / "reference/micropython/esp32/__init__.pyi"],
            target,
            write_back=True,
            copy_params=True,
            copy_returns=True,
        )
    )
    exports = {
        node.name for node in ast.parse(target.read_text(encoding="utf-8")).body if isinstance(node, (ast.ClassDef, ast.FunctionDef))
    }
    assert "RMTRX" not in exports
    assert "bt_controller_mem_release" not in exports


def test_optional_rp2350_export_not_fabricated_on_rp2040(tmp_path: Path, pytestconfig: pytest.Config) -> None:
    from stubber.codemod.enrich import enrich_file, source_target_candidates

    reference = pytestconfig.rootpath / "reference"
    target = tmp_path / "rp2.pyi"
    shutil.copyfile(pytestconfig.rootpath / "stubs/micropython-v1_29_0-rp2-RPI_PICO/rp2.pyi", target)
    sources = sorted(match.source for match in source_target_candidates(reference / "micropython/rp2", target))
    list(enrich_file(sources, target, write_back=True, copy_params=True, copy_returns=True))
    module = ast.parse(target.read_text(encoding="utf-8"))
    assert "HSTX" not in {node.name for node in module.body if isinstance(node, (ast.ClassDef, ast.FunctionDef))}
    assert not any(isinstance(node, ast.ImportFrom) and node.module == "rp2.HSTX" for node in module.body)
