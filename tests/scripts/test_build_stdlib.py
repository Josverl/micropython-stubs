from __future__ import annotations

import ast
import importlib.machinery
import importlib.util
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import patch

import pytest


def _load_build_module() -> ModuleType:
    repo_root = Path(__file__).resolve().parents[2]
    script_path = repo_root / "publish" / "micropython-stdlib-stubs" / "build.py"
    spec = importlib.util.spec_from_file_location("build_stdlib", script_path)
    assert spec is not None and isinstance(spec.loader, importlib.machinery.SourceFileLoader)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    with patch("mpflash.versions.get_stable_mp_version", return_value="1.29.0"):
        spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize(
    "content, expected",
    [
        ("public: int\n_private: str\nalias = int\n", {"public", "_private", "alias"}),
        ("class Example:\n    member: int\n\ndef f():\n    local = 1\n", set()),
    ],
)
def test_find_toplevel_vars_does_not_collect_members_or_locals(tmp_path: Path, content: str, expected: set[str]):
    mod = _load_build_module()
    package = tmp_path / "module"
    package.mkdir()
    (package / "__init__.pyi").write_text(content, encoding="utf-8")

    assert mod.find_toplevel_vars(package) == expected


def test_find_toplevel_vars_resolves_firmware_module_filename(tmp_path: Path):
    mod = _load_build_module()
    (tmp_path / "os.pyi").write_text('sep: str = "/"\n', encoding="utf-8")

    assert mod.find_toplevel_vars(tmp_path / "os") == {"sep"}


def test_update_public_interface_does_not_replace_other_lists(tmp_path: Path):
    mod = _load_build_module()
    module = tmp_path / "collections.pyi"
    module.write_text('__all__ = ["old"]\nother = ["untouched"]\n', encoding="utf-8")

    mod.update_public_interface(mod.Boost("collections", all=["deque", "namedtuple"]), module)

    assignments = ast.parse(module.read_text(encoding="utf-8")).body
    assert isinstance(assignments[0], ast.Assign)
    assert isinstance(assignments[1], ast.Assign)
    assert ast.literal_eval(assignments[0].value) == ["deque", "namedtuple"]
    assert ast.literal_eval(assignments[1].value) == ["untouched"]


def test_compatibility_patches_preserve_unrelated_names_and_imports(tmp_path: Path):
    mod = _load_build_module()
    ssl = tmp_path / "ssl.pyi"
    ssl.write_text(
        'description = "def create_default_context"\n'
        "def create_default_context(): ...\n"
        "if sys.version_info < (3, 12):\n"
        "    def wrap_socket(): ...\n",
        encoding="utf-8",
    )

    mod.change_lines(tmp_path)

    tree = ast.parse(ssl.read_text(encoding="utf-8"))
    assert isinstance(tree.body[0], ast.Assign)
    assert isinstance(tree.body[1], ast.FunctionDef)
    assert isinstance(tree.body[2], ast.If)
    assert ast.literal_eval(tree.body[0].value) == "def create_default_context"
    assert tree.body[1].name == "__mpy_has_no_create_default_context"
    assert ast.literal_eval(tree.body[2].test) is True


def test_update_public_interface_handles_multiline_all(tmp_path: Path):
    mod = _load_build_module()
    module = tmp_path / "collections.pyi"
    module.write_text('__all__ = [\n    "old",\n]\n', encoding="utf-8")

    mod.update_public_interface(mod.Boost("collections", all=["deque"]), module)

    assignment = ast.parse(module.read_text(encoding="utf-8")).body[0]
    assert isinstance(assignment, ast.Assign)
    assert ast.literal_eval(assignment.value) == ["deque"]


def test_update_module_vars_handles_multiline_declarations_without_mutating_keep(tmp_path: Path):
    mod = _load_build_module()
    module = tmp_path / "builtins.pyi"
    module.write_text(
        "unavailable: tuple[\n    int,\n    str,\n]\nsupported: int\n_helper: str\nIOError = OSError\nNotImplemented: object\n",
        encoding="utf-8",
    )
    keep = {"supported"}

    mod.update_module_vars(module, keep)

    tree = ast.parse(module.read_text(encoding="utf-8"))
    targets: list[ast.expr] = [node.target for node in tree.body if isinstance(node, ast.AnnAssign)]
    targets.extend(target for node in tree.body if isinstance(node, ast.Assign) for target in node.targets)
    assert {target.id for target in targets if isinstance(target, ast.Name)} == {"supported", "_helper", "IOError", "NotImplemented"}
    assert keep == {"supported"}


def test_update_preserves_processing_order_without_merge_or_build(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    mod = _load_build_module()
    package = tmp_path / "publish/micropython-stdlib-stubs"
    package.mkdir(parents=True)
    (tmp_path / "stubs/micropython-v1_29_0-docstubs").mkdir(parents=True)
    board = tmp_path / "stubs/micropython-v1_29_0-esp32-ESP32_GENERIC"
    board.mkdir()
    (tmp_path / "repos/typeshed").mkdir(parents=True)
    monkeypatch.setattr(mod, "readconfig", lambda _: SimpleNamespace(config_path=tmp_path))
    stages = [
        "update_mpy_shed",
        "update_asyncio_manual",
        "promote_mp_available_from_conditionals",
        "do_post_processing",
        "add_type_ignore",
        "comment_out_lines",
        "change_lines",
        "apply_micropython_patches",
        "update_typing_pyi",
    ]
    calls = []

    def stage(name):
        def record(*args, **kwargs):
            calls.append(name)

        return record

    for name in stages + ["merge_docstubs_into_stdlib", "update_stdlib_from_typeshed", "publish_stdlib"]:
        monkeypatch.setattr(mod, name, stage(name))
    monkeypatch.setattr(mod.subprocess, "check_call", lambda command, **kwargs: calls.append(command[0]))

    mod.update.callback(version="v1.29.0", clone=False, typeshed=False, merge=False, clean=False, build=False)

    assert calls == stages + ["ruff"]
    assert (package / "pyproject.toml").exists()


def test_update_module_vars_keeps_known_micropython_builtins(tmp_path: Path):
    mod = _load_build_module()
    builtins_stub = tmp_path / "builtins.pyi"
    builtins_stub.write_text(
        "NotImplemented: _NotImplementedType\nIOError = OSError\nEnvironmentError = OSError\n",
        encoding="utf-8",
    )

    mod.update_module_vars(builtins_stub, set())

    assert ast.dump(ast.parse(builtins_stub.read_text(encoding="utf-8"))) == ast.dump(
        ast.parse("NotImplemented: _NotImplementedType\nIOError = OSError\n")
    )


def test_required_patch_failure_reports_path_without_changing_file(tmp_path: Path):
    mod = _load_build_module()
    io_stub = tmp_path / "stdlib/io.pyi"
    io_stub.parent.mkdir()
    original = "class OtherStream: ...\n"
    io_stub.write_text(original, encoding="utf-8")

    with pytest.raises(ValueError) as failure:
        mod.patch_micropython_io(tmp_path)

    assert str(io_stub) in str(failure.value)
    assert io_stub.read_text(encoding="utf-8") == original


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
