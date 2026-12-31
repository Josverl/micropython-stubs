from __future__ import annotations

import ast
import importlib.util
import json
import re
import shutil
import subprocess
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


def test_merge_builtins_keeps_typed_parameters_and_adds_docstrings(tmp_path: Path):
    mod = _load_build_module()
    target = tmp_path / "stdlib" / "builtins.pyi"
    target.parent.mkdir()
    target.write_text(
        "def hasattr(obj: object, name: str, /) -> bool: ...\ndef isinstance(obj: object, class_or_tuple: _ClassInfo, /) -> bool: ...\n",
        encoding="utf-8",
    )
    docstubs = tmp_path / "docstubs"
    source = docstubs / "builtins" / "__init__.pyi"
    source.parent.mkdir(parents=True)
    source.write_text(
        'def hasattr(object, name, /) -> bool:\n    """Check for an attribute."""\n    ...\n'
        'def isinstance(object, classinfo, /) -> bool:\n    """Check the object type."""\n    ...\n',
        encoding="utf-8",
    )

    mod.merge_docstubs_into_stdlib(dist_stdlib_path=tmp_path, docstubs_path=docstubs, boardstub_path=tmp_path / "board")

    functions = {node.name: node for node in ast.parse(target.read_text(encoding="utf-8")).body if isinstance(node, ast.FunctionDef)}
    assert ast.unparse(functions["hasattr"].args) == "obj: object, name: str, /"
    assert ast.get_docstring(functions["hasattr"]) == "Check for an attribute."
    assert ast.unparse(functions["isinstance"].args) == "obj: object, class_or_tuple: _ClassInfo, /"
    assert ast.get_docstring(functions["isinstance"]) == "Check the object type."


def test_patch_sys_print_exception_restricts_text_streams(tmp_path: Path):
    mod = _load_build_module()
    sys_stub = tmp_path / "stdlib" / "sys" / "__init__.pyi"
    sys_stub.parent.mkdir(parents=True)
    original = (
        "from _typeshed import Incomplete, SupportsWrite, MaybeNone\n"
        "def print_exception(exc: Exception | BaseException, file: IOBase_mp | SupportsWrite[str] = stdout, /) -> None: ...\n"
    )
    sys_stub.write_text(original, encoding="utf-8")

    mod.patch_sys_print_exception(tmp_path)
    once = sys_stub.read_text(encoding="utf-8")
    mod.patch_sys_print_exception(tmp_path)

    assert sys_stub.read_text(encoding="utf-8") == once
    assert "IOBase_mp | TextIO" in once
    assert "SupportsWrite" not in once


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


@pytest.mark.parametrize("version", ["v1.29.0", "v1.30.0-preview"])
def test_patch_micropython_codec_signatures_preserves_bodies(tmp_path: Path, version: str):
    mod = _load_build_module()
    target = tmp_path / "stdlib" / "builtins.pyi"
    target.parent.mkdir()
    target.write_text(
        "from typing_extensions import Literal\n"
        "class str:\n"
        "    @overload\n    def __new__(cls, object: object = ...) -> Self: ...\n"
        "    @overload\n    def __new__(cls, object: ReadableBuffer, encoding: str = ..., errors: str = ...) -> Self: ...\n"
        '    def encode(self, encoding="utf-8") -> bytes:\n        """Encode text."""\n        ...\n'
        "class bytes:\n"
        "    @overload\n    def __new__(cls, string: str, /, encoding: str, errors: str = ...) -> Self: ...\n"
        '    def decode(self, encoding="utf-8", errors="strict") -> str:\n        """Decode bytes."""\n        ...\n'
        "class bytearray:\n"
        "    @overload\n    def __init__(self, string: str, /, encoding: str, errors: str = ...) -> None: ...\n"
        '    def decode(self, encoding: str = "utf-8", errors: str = "strict") -> str: ...\n',
        encoding="utf-8",
    )
    original = ast.parse(target.read_text(encoding="utf-8"))

    mod.patch_micropython_codec_signatures(tmp_path, version)
    once = target.read_text(encoding="utf-8")
    mod.patch_micropython_codec_signatures(tmp_path, version)
    assert target.read_text(encoding="utf-8") == once
    patched = ast.parse(once)

    for class_name, method_name, result in (("str", "encode", "bytes"), ("bytes", "decode", "str"), ("bytearray", "decode", "str")):
        old_class = next(node for node in original.body if isinstance(node, ast.ClassDef) and node.name == class_name)
        new_class = next(node for node in patched.body if isinstance(node, ast.ClassDef) and node.name == class_name)
        old_method = next(node for node in old_class.body if isinstance(node, ast.FunctionDef) and node.name == method_name)
        new_method = next(node for node in new_class.body if isinstance(node, ast.FunctionDef) and node.name == method_name)
        assert ast.dump(ast.Module(body=old_method.body, type_ignores=[])) == ast.dump(ast.Module(body=new_method.body, type_ignores=[]))
        assert [arg.arg for arg in new_method.args.posonlyargs] == ["self", "encoding", "errors"]
        assert not new_method.args.args and not new_method.args.kwonlyargs
        assert ast.unparse(new_method.args.posonlyargs[1].annotation) == "Literal['utf-8', 'utf8', 'ascii']"
        assert ast.unparse(new_method.args.posonlyargs[2].annotation) == "str"
        assert ast.unparse(new_method.returns) == result


def test_patch_micropython_codec_signatures_rejects_missing_method(tmp_path: Path):
    mod = _load_build_module()
    target = tmp_path / "stdlib" / "builtins.pyi"
    target.parent.mkdir()
    target.write_text(
        "from typing_extensions import Literal\n"
        "class str:\n    def encode(self): ...\n    def __new__(cls, object, encoding): ...\n"
        "class bytes:\n    def decode(self): ...\n    def __new__(cls, string, encoding): ...\n"
        "class bytearray:\n    ...\n",
        encoding="utf-8",
    )
    with pytest.raises(RuntimeError, match=r"bytearray\.decode"):
        mod.patch_micropython_codec_signatures(tmp_path, "v1.29.0")


def test_codec_patch_does_not_change_older_versions(tmp_path: Path):
    mod = _load_build_module()
    target = tmp_path / "stdlib" / "builtins.pyi"
    target.parent.mkdir()
    target.write_text("unchanged", encoding="utf-8")
    mod.patch_micropython_codec_signatures(tmp_path, "v1.28.0")
    mod.remove_unsupported_builtin_methods(tmp_path, "v1.28.0")
    mod.patch_micropython_sequence_operations(tmp_path, "v1.28.0")
    mod.patch_micropython_runtime_interfaces(tmp_path, "v1.28.0")
    mod.patch_micropython_oserror_subclasses(tmp_path, "v1.28.0")
    assert target.read_text(encoding="utf-8") == "unchanged"


def test_ssl_context_patch_preserves_api_and_is_idempotent(tmp_path: Path):
    mod = _load_build_module()
    target = tmp_path / "stdlib" / "ssl.pyi"
    target.parent.mkdir()
    target.write_text(
        "class Other:\n"
        "    def __new__(cls, optional=None): ...\n"
        "class SSLContext(Base):\n"
        "    if sys.version_info >= (3, 10):\n"
        "        # Using the default (None) for the `protocol` parameter is deprecated,\n"
        "        # but there isn't a good way of marking that in the stub unless/until PEP 702 is accepted\n"
        "        # Preserve unrelated comments.\n"
        "        def __new__(cls, protocol: int | None = None, *args, **kwargs) -> Self: ...\n"
        "    else:\n"
        "        def __new__(cls, protocol: int = ..., *args, **kwargs) -> Self: ...\n"
        "    class Nested:\n"
        "        def __new__(cls, optional=None): ...\n"
        "    def wrap_socket(self, sock): ...\n",
        encoding="utf-8",
    )

    mod.patch_micropython_ssl_context(tmp_path)
    once = target.read_text(encoding="utf-8")
    mod.patch_micropython_ssl_context(tmp_path)
    assert target.read_text(encoding="utf-8") == once
    assert once.count("def __new__(cls, optional=None): ...") == 2
    assert "# Preserve unrelated comments." in once
    assert "default (None)" not in once and "PEP 702" not in once
    assert "def wrap_socket(self, sock): ..." in once
    tree = ast.parse(once)
    cls = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "SSLContext")
    conditional = next(node for node in cls.body if isinstance(node, ast.If))
    constructors = [node for node in ast.walk(conditional) if isinstance(node, ast.FunctionDef) and node.name == "__new__"]
    assert len(constructors) == 2
    for constructor in constructors:
        assert [arg.arg for arg in constructor.args.posonlyargs] == ["cls", "protocol"]
        assert ast.unparse(constructor.args.posonlyargs[1].annotation) == "int"
        assert not constructor.args.args and not constructor.args.kwonlyargs
        assert not constructor.args.defaults and not constructor.args.vararg and not constructor.args.kwarg
        assert ast.unparse(constructor.returns) == "Self"


def test_ssl_context_patch_rejects_missing_constructor(tmp_path: Path):
    mod = _load_build_module()
    target = tmp_path / "stdlib" / "ssl.pyi"
    target.parent.mkdir()
    target.write_text("class SSLContext:\n    pass\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="SSLContext.__new__"):
        mod.patch_micropython_ssl_context(tmp_path)


@pytest.mark.parametrize("version", ["v1.29.0", "v1.30.0-preview"])
def test_builtin_patches_run_after_docstub_enrichment(tmp_path: Path, version: str):
    mod = _load_build_module()
    root = Path(__file__).resolve().parents[2]
    target = tmp_path / "stdlib" / "builtins.pyi"
    target.parent.mkdir()
    source = root / "publish" / "micropython-stdlib-stubs" / "stdlib"
    for module in ("builtins.pyi", "array.pyi", "typing.pyi", "_collections_abc.pyi", "types.pyi", "io.pyi", "sys/__init__.pyi"):
        dest = target.parent / module
        dest.parent.mkdir(exist_ok=True)
        shutil.copyfile(source / module, dest)
    mod.update_asyncio_manual(root / "reference", tmp_path)
    flat_version = mod.clean_version(version, flat=True)

    mod.merge_docstubs_into_stdlib(
        dist_stdlib_path=tmp_path,
        docstubs_path=root / "stubs" / f"micropython-{flat_version}-docstubs",
        boardstub_path=tmp_path / "no-firmware-builtins",
    )
    mod.apply_micropython_patches(root / "reference", tmp_path, version)
    mod.update_typing_pyi(root, tmp_path)
    patched = {path: path.read_bytes() for path in target.parent.rglob("*.pyi")}
    mod.patch_micropython_sequence_operations(tmp_path, version)
    mod.patch_micropython_runtime_interfaces(tmp_path, version)
    mod.patch_micropython_oserror_subclasses(tmp_path, version)
    assert all(path.read_bytes() == data for path, data in patched.items())

    module = ast.parse(target.read_text(encoding="utf-8"))
    for class_name, method_name in (("str", "encode"), ("bytes", "decode"), ("bytearray", "decode")):
        cls = next(node for node in module.body if isinstance(node, ast.ClassDef) and node.name == class_name)
        method = next(node for node in cls.body if isinstance(node, ast.FunctionDef) and node.name == method_name)
        assert [arg.arg for arg in method.args.posonlyargs] == ["self", "encoding", "errors"]
        assert ast.unparse(method.args.posonlyargs[1].annotation) == "Literal['utf-8', 'utf8', 'ascii']"
    bytes_class = next(node for node in module.body if isinstance(node, ast.ClassDef) and node.name == "bytes")
    decode = next(node for node in bytes_class.body if isinstance(node, ast.FunctionDef) and node.name == "decode")
    assert "Decode the bytes object" in (ast.get_docstring(decode) or "")
    for name, absent in (("str", {"ljust", "rjust"}), ("int", {"bit_length"})):
        cls = next(node for node in module.body if isinstance(node, ast.ClassDef) and node.name == name)
        assert not absent.intersection(node.name for node in cls.body if isinstance(node, ast.FunctionDef))
    assert not {"BlockingIOError", "ConnectionError", "ConnectionResetError", "FileNotFoundError", "TimeoutError"}.intersection(
        cls.name for cls in module.body if isinstance(cls, ast.ClassDef)
    )
    io_module = ast.parse((target.parent / "io.pyi").read_text(encoding="utf-8"))
    assert not any(alias.name == "BlockingIOError" for node in io_module.body if isinstance(node, ast.ImportFrom) for alias in node.names)
    io_exports = next(
        node.value
        for node in io_module.body
        if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == "__all__" for target in node.targets)
    )
    assert "BlockingIOError" not in ast.literal_eval(io_exports)


BUILTINS_CONSUMER = """\
import asyncio
import sys
from array import array
from asyncio.core import TimeoutError as AsyncioTimeoutError
from types import ModuleType
from typing import Literal, Mapping, MutableSequence, Sequence
from typing_extensions import assert_type

def check(codec: Literal["utf-8", "utf8", "ascii"], dynamic: str) -> None:
    assert_type("text".encode(), bytes)
    assert_type("text".encode(codec, "strict"), bytes)
    assert_type(b"text".decode("utf8"), str)
    assert_type(bytearray(b"text").decode("ascii", "ignore"), str)
    assert_type(str(), str)
    assert_type(str(42), str)
    assert_type(str(b"text", codec, "strict"), str)
    assert_type(bytes("text", codec), bytes)
    assert_type(bytearray("text", dynamic), bytearray)
    assert_type(int(1).to_bytes(1, "little"), bytes)
    assert_type(dynamic.center(8), str)
    "text".encode("latin-1")  # error
    b"text".decode("UTF-8")  # error
    bytearray(b"text").decode("latin-1")  # error
    "text".encode(encoding="utf-8")  # error
    b"text".decode(errors="ignore")  # error
    bytearray(b"text").decode(encoding="ascii")  # error
    "text".encode(dynamic)  # error
    "text".encode("utf-8", "strict", "extra")  # error
    b"text".decode(123)  # error
    str(object=42)  # error
    str(b"text", errors="strict")  # error
    str(b"text", "latin-1")  # error
    bytes("text", "UTF-8")  # error
    bytes("text", encoding="utf-8")  # error
    bytearray("text", encoding="utf-8")  # error
    (42).bit_length()  # error
    "text".ljust(8)  # error
    "text".rjust(8)  # error

def write_slice(seq: MutableSequence[int]) -> None:
    seq[:] = (1, 2)
    seq[:] = range(2)  # error

def read_first(seq: Sequence[int]) -> int:
    return seq[0]

def check_sequences(xs: list[int], data: bytearray, values: array[int]) -> None:
    write_slice(xs)
    xs[:] = [1, 2]
    xs[:] = (1, 2)
    xs[:] = range(2)  # error
    xs[:] = ["wrong element type"]  # error
    xs[0] = 1
    del xs[0]
    values[0] = 1
    data[0] = 1
    data[:] = b"text"
    data[:] = bytearray(b"text")
    data[:] = array("B", [1, 2])
    data[:] = memoryview(b"text")
    data[:] = [1, 2]  # error
    assert_type(b"a" in data, bool)
    assert_type(read_first(data), int)
    assert_type(read_first(values), int)
    write_slice(data)  # error
    write_slice(values)  # error
    del data[0]  # error
    del values[:]  # error

def check_mapping(mapping: Mapping[int, str]) -> None:
    values = {1: "a", 2: "b"}
    assert_type(list(values.keys()), list[int])
    assert_type(list(values.items()), list[tuple[int, str]])
    assert_type(1 in values.keys(), bool)
    assert_type(len(values.keys()), int)
    assert_type(set(values.keys()) & {1}, set[int])
    values.keys() & {1}  # error
    {1} & values.keys()  # error
    values.keys().isdisjoint({1})  # error
    values.items() & {(1, "a")}  # error
    assert_type(list(mapping.keys()), list[int])
    mapping.keys() | {1}  # error

def check_split(text: str) -> None:
    assert_type(text.rsplit(), list[str])
    assert_type(text.rsplit(None), list[str])
    assert_type(text.rsplit(None, -2), list[str])
    assert_type(text.rsplit(" ", 1), list[str])
    text.rsplit(sep=" ")  # error
    text.rsplit(" ", maxsplit=1)  # error

def check_module_and_streams(package: ModuleType) -> None:
    assert_type(package.__path__, str)
    assert_type(package.__path__.split("/"), list[str])
    package.__path__.append("other")  # error
    sys.print_exception(ValueError(), sys.stdout)
    sys.print_exception(ValueError(), sys.stderr)
    sys.stdout.write("text")
    sys.stdin = sys.stdin  # mypy error
    sys.stdout = sys.stdout  # mypy error
    sys.stderr = sys.stderr  # mypy error

def check_exceptions(exc: BaseException, err: OSError, stop: StopIteration) -> None:
    assert_type(exc.value, object)
    assert_type(exc.errno, object)
    assert_type(err.errno, object)
    assert_type(stop.value, object)
    if isinstance(err.errno, int):
        assert_type(err.errno + 1, int)
    exc.value = None  # error
    err.errno = 1  # error
    print(exc.__cause__)  # error
    print(exc.__context__)  # error
    print(exc.__suppress_context__)  # error

def check_oserror_subclasses(code: int) -> None:
    assert_type(OSError(code), OSError)
    assert_type(asyncio.TimeoutError(), AsyncioTimeoutError)
    FileNotFoundError()  # error
    ConnectionResetError()  # error
    TimeoutError()  # error
    from io import BlockingIOError  # error
"""


@pytest.mark.parametrize("checker", ["pyright", "mypy"])
def test_builtin_differences_in_generated_stdlib(tmp_path: Path, checker: str):
    mod = _load_build_module()
    root = Path(__file__).resolve().parents[2]
    source = root / "publish" / "micropython-stdlib-stubs"
    typings = tmp_path / "typings"
    for folder in ("stdlib", "stubs"):
        shutil.copytree(source / folder, typings / folder)
    shutil.copytree(root / "reference" / "_mpy_shed", typings / "_mpy_shed")
    mod.patch_micropython_codec_signatures(typings, "v1.29.0")
    mod.remove_unsupported_builtin_methods(typings, "v1.29.0")
    mod.patch_micropython_sequence_operations(typings, "v1.29.0")
    mod.patch_micropython_runtime_interfaces(typings, "v1.29.0")
    mod.patch_micropython_oserror_subclasses(typings, "v1.29.0")
    (tmp_path / "consumer.py").write_text(BUILTINS_CONSUMER, encoding="utf-8")
    shutil.copyfile(root / "tests" / "quality_tests" / "feat_stdlib" / "check_bytes.py", tmp_path / "snippet.py")

    if checker == "pyright":
        config = tmp_path / "pyrightconfig.json"
        config.write_text(
            json.dumps(
                {
                    "include": ["consumer.py", "snippet.py"],
                    "typeshedPath": "typings",
                    "stubPath": "typings",
                    "pythonVersion": "3.10",
                    "reportMissingModuleSource": "none",
                    "reportUnnecessaryTypeIgnoreComment": "error",
                }
            ),
            encoding="utf-8",
        )
        args = ["--project", str(config), "--outputjson"]
    else:
        config = tmp_path / "mypy.ini"
        config.write_text(
            "[mypy]\ncustom_typeshed_dir = typings\nmypy_path = typings\nno_site_packages = True\npython_version = 3.10\n",
            encoding="utf-8",
        )
        args = [
            "--config-file",
            str(config),
            "--no-incremental",
            "--warn-unused-ignores",
            "--cache-dir",
            str(tmp_path / ".mypy_cache"),
            "consumer.py",
            "snippet.py",
        ]
    result = subprocess.run([sys.executable, "-m", checker, *args], cwd=tmp_path, capture_output=True, text=True, timeout=120)
    assert result.returncode == 1, result.stdout + result.stderr
    if checker == "pyright":
        diagnostics = json.loads(result.stdout)["generalDiagnostics"]
        assert all(Path(d["file"]).name == "consumer.py" for d in diagnostics), result.stdout
        error_lines = {d["range"]["start"]["line"] + 1 for d in diagnostics if d["severity"] == "error"}
    else:
        assert not result.stderr, result.stderr
        assert not re.search(r"^snippet\.py:\d+: error:", result.stdout, re.MULTILINE), result.stdout
        error_lines = {int(line) for line in re.findall(r"^consumer\.py:(\d+): error:", result.stdout, re.MULTILINE)}
    expected = {i for i, line in enumerate(BUILTINS_CONSUMER.splitlines(), 1) if line.endswith(("# error", f"# {checker} error"))}
    assert error_lines == expected, result.stdout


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
