from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest


def _load_build_module() -> ModuleType:
    repo_root = Path(__file__).resolve().parents[2]
    script_path = repo_root / "publish" / "micropython-stdlib-stubs" / "build.py"
    spec = importlib.util.spec_from_file_location("build_stdlib", script_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_update_module_vars_keeps_known_micropython_builtins(tmp_path: Path):
    mod = _load_build_module()
    builtins_stub = tmp_path / "builtins.pyi"
    builtins_stub.write_text(
        "NotImplemented: _NotImplementedType\nIOError = OSError\nEnvironmentError = OSError\n",
        encoding="utf-8",
    )

    mod.update_module_vars(builtins_stub, set())

    assert builtins_stub.read_text(encoding="utf-8").splitlines() == [
        "NotImplemented: _NotImplementedType",
        "IOError = OSError",
        "# EnvironmentError = OSError",
    ]


@pytest.mark.parametrize("bytes_declaration", ["class bytes(Sequence[int]):", "class bytes:"])
def test_patch_micropython_builtins_adds_bytes_format(tmp_path: Path, bytes_declaration: str):
    mod = _load_build_module()
    reference_path = tmp_path / "reference"
    source_stub = reference_path / "_mpy_shed" / "_mpy_builtins.pyi"
    source_stub.parent.mkdir(parents=True)
    source_stub.write_text("# BEGIN: BUILTINS\n# END: BUILTINS\n", encoding="utf-8")

    dist_stdlib_path = tmp_path / "dist"
    builtins_stub = dist_stdlib_path / "stdlib" / "builtins.pyi"
    builtins_stub.parent.mkdir(parents=True)
    original = f"{bytes_declaration}\n    def decode(self) -> str: ...\n\nclass object: ...\n"
    builtins_stub.write_text(original, encoding="utf-8")

    mod.patch_micropython_builtins(reference_path, dist_stdlib_path)
    mod.patch_micropython_builtins(reference_path, dist_stdlib_path)

    bytes_format = "    def format(self, *args: object, **kwargs: object) -> bytes: ...\n"
    assert builtins_stub.read_text(encoding="utf-8") == original.replace(f"{bytes_declaration}\n", f"{bytes_declaration}\n{bytes_format}")


def test_patch_micropython_io_restores_stream_inheritance(tmp_path: Path):
    mod = _load_build_module()
    io_stub = tmp_path / "stdlib" / "io.pyi"
    io_stub.parent.mkdir(parents=True)
    io_stub.write_text(
        "from _io import (\n"
        "    BytesIO as BytesIO,\n"
        ")\n"
        "from _io import (\n"
        "    StringIO as StringIO,\n"
        ")\n\n"
        "class StringIO:\n"
        "    ...\n\n"
        "class BytesIO:\n"
        "    ...\n",
        encoding="utf-8",
    )

    mod.patch_micropython_io(tmp_path)
    mod.patch_micropython_io(tmp_path)

    content = io_stub.read_text(encoding="utf-8")
    assert content.count("class StringIO(IOBase_mp):") == 1
    assert content.count("class BytesIO(IOBase_mp):") == 1
    assert content.count("    def getvalue(self) -> str: ...") == 1
    assert content.count("    def getvalue(self) -> bytes: ...") == 1
    assert content.count("    def read(self, size: int | None = -1, /) -> str: ...") == 1
    assert content.count("    def read(self, size: int | None = -1, /) -> bytes: ...") == 1
    assert content.count("    def write(self, s: str, /) -> int: ...") == 1
    assert content.count("    def write(self, b: AnyReadableBuf, /) -> int: ...") == 1
    assert "StringIO as StringIO" not in content
    assert "BytesIO as BytesIO" not in content
