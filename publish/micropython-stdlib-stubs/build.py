"""
Update the micropython-stlib-stubs
- based on typeshed
- merged with (some) micropython documentation.`

"""

import json
import re
import shutil
import subprocess
import time
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Union

import libcst as cst
import rich_click as click
from libcst.codemod import CodemodContext
from libcst.codemod.visitors import AddImportsVisitor, RemoveImportsVisitor
from loguru import logger as log
from mpflash.versions import clean_version, get_stable_mp_version
from packaging.version import Version
from stubber.codemod.enrich import enrich_file, enrich_folder
from stubber.modcat import STDLIB_ONLY_MODULES
from stubber.publish.database import get_database
from stubber.utils import do_post_processing
from stubber.utils.config import readconfig

try:
    import tomllib
except ImportError:
    import tomli as tomllib

STDLIB_PACKAGE_NAME = "micropython-stdlib-stubs"
STDLIB_PYPI_URL = "https://pypi.org/pypi/micropython-stdlib-stubs/json"

# these modules will be kept in the stdlib folder
STDLIB_MODULES_TO_KEEP = list(
    set(STDLIB_ONLY_MODULES)
    | set(
        [
            "_typeshed",
            "asyncio",
            "collections",
            "sys",
            "os",
            "__future__",
            "_ast",
            "_codecs",
            "_collections_abc",
            "_decimal",
            "abc",
            "array",
            "builtins",
            "io",
            "re",
            # "socket",
            "sys",
            "types",
            "typing_extensions",
            "typing",
            "tls",
            "ssl",
            "enum",
            # "functools",
            # "queue",
            # "selectors",
            "sre_compile",
            "sre_constants",
            "sre_parse",
        ]
    )
)


# try to limit the "overspeak" of python modules to the bare minimum
STDLIB_MODULES_TO_REMOVE = [
    "_typeshed/_type_checker_internals.pyi",
    "_typeshed/README.md",
    "_typeshed/wsgi.pyi",
    #
    "os/path.pyi",
    "sys/_monitoring.pyi",
    #
    "asyncio/subprocess.pyi",
    "asyncio/base_subprocess.pyi",
    "asyncio/taskgroups.pyi",
    "asyncio/taskgroups.pyi",
    "asyncio/windows_events.pyi",
    "asyncio/windows_utils.pyi",
    #
    "json/decoder.pyi",
    "json/encoder.pyi",
    "json/tool.pyi",
    "json/scanner.pyi",
]
# These builtins can differ per MicroPython port, so preserve the supported union.
MICROPYTHON_BUILTINS_TO_KEEP = {
    "IOError",
    "NotImplemented",
}


TYPE_IGNORES = [
    # cannot be based on itself
    ("os", ["path = _path"]),
    # reportAttributeAccessIssue
    ("asyncio/taskgroups", [": Context", "from contextvars import Context"]),
    ("asyncio/base_events", [": Context", "from contextvars import Context"]),
    ("asyncio/base_futures", [": Context", "from contextvars import Context"]),
    ("asyncio/events", [": Context", "from contextvars import Context"]),
    ("asyncio/runners", [": Context", "from contextvars import Context"]),
    # reportInvalidTypeArguments
    ("_typeshed", ["Field[Any]"]),
    # reportArgumentType Literal not assignable to [type]
    (
        "builtins",
        [
            ": int = -1",
            ": int = 0",
            " | None = None",
            ": bool = True",
            ": bool = False",
            ': str | None = "',
            ': str = "',
            '| bytearray = b"',
            ': bytes = b"',
        ],
    ),
    (
        "collections",
        [
            "deque[_T]",  #  Expected no type arguments for class
            "OrderedDict[",  #  Expected no type arguments for class "OrderedDict"
            "class deque(stdlib_deque):",
            "class OrderedDict(stdlib_OrderedDict):",
            ": _T, /",  ## TypeVar appears only once in generic function signature
            "[_KT, _VT]",  # TypeVar appears only once in generic function signature
            ": _T,",  # TypeVar appears only once in generic function signature
            ": _KT,",  # TypeVar appears only once in generic function signature
            ": _VT,",  # TypeVar appears only once in generic function signature
            "-> _T:",  # TypeVar appears only once in generic function signature
            "-> _KT:",  # TypeVar appears only once in generic function signature
            "-> _VT:",  # TypeVar appears only once in generic function signature
            "Iterator[_T]",
            "Iterator[_KT]",
        ],
    ),
    ("io", ["from io import *"]),
]

# comment out some lines to hide the existance of CPython apis that do not exists in MicroPython
COMMENT_OUT_LINES = [
    ("asyncio", ["from .subprocess import *"]),
    (
        "os",
        [
            "from . import path as _path",
            "def _exit(status: int) -> NoReturn: ...",
        ],
    ),
]

# change some lines to hide the existance of CPython apis that do not exists in MicroPython
# this is for things such as function or classdefs that extend beyond a single line
CHANGE_LINES = [
    (
        "ssl",
        [
            ("def create_default_context", "def __mpy_has_no_create_default_context"),
            ("if sys.version_info < (3, 12):", "if True:"),  # force def wrap_socket to be seen.
        ],
    ),
]


@dataclass
class Boost:
    """
    Boost class for enriching stdlib-stubs with information from MicroPython-stubs.

    Attributes:
        stub_name (str): The name of the stub file in stdlib.
        docstub (str): The name of the docstub file in docstubs, or empty if no enrichment is needed.
        file (Union[Path, str]): The name of the file in stdlib, or empty if it is the same as stub_name.
        all (List[str]): The __all__ list to use for the module, or empty if no update is needed.
    """

    stub_name: str
    source: str = ""
    target: Union[Path, str] = ""
    all: List[str] = field(default_factory=list)  # type: ignore

    def __post_init__(self):
        """Fill in the source name and resolve the target within stdlib."""
        self.source = self.source or self.stub_name
        self.target = Path("stdlib") / (self.target or self.stub_name)


# match "var: type",
re_var_typ = re.compile(r"^([\w\_]+)\s*:\s*\w+")
# match var= value
re_var_val = re.compile(r"^([\w\_]+)\s*=\s*\w+")


def find_toplevel_vars(module: Path) -> set:
    """Find the top level variables defined in a module."""
    keep = set()
    if module.is_dir():
        module = module / "__init__.pyi"
    if not module.exists():
        return keep
    with open(module, "r", encoding="utf-8") as f:
        for line in f.readlines():
            if match := re_var_typ.match(line):
                keep.add(match.group(1))
            elif match := re_var_val.match(line):
                keep.add(match.group(1))
    return keep


def update_module_vars(module: Path, keep: set):
    """
    Update the module top level  variables to only keep the ones
    in the `keep` set or starting with _ .
    """
    if module.is_dir():
        module = module / "__init__.pyi"
    if module.stem == "builtins":
        keep.update(MICROPYTHON_BUILTINS_TO_KEEP)
    with open(module, "r", encoding="utf-8") as f:
        lines = f.readlines()
    with open(module, "w", encoding="utf-8") as f:
        for line in lines:
            if match := re_var_typ.match(line):
                if match.group(1) in keep or match.group(1).startswith("_"):
                    f.write(line)
                else:
                    f.write(f"# {line}")
            elif match := re_var_val.match(line):
                if match.group(1) in keep or match.group(1).startswith("_"):
                    f.write(line)
                else:
                    f.write(f"# {line}")
            else:
                f.write(line)


def promote_mp_available_from_conditionals(folder: Path):
    """
    Promote ``@mp_available``-decorated functions out of platform conditionals.

    In typeshed some MicroPython functions (e.g. ``os.statvfs``, ``os.sync``) are only
    defined inside ``if sys.platform != "win32":`` blocks.  On Windows, type-checkers
    evaluate that condition as ``False`` and hide those functions, so
    ``from os import statvfs`` reports an unknown import symbol.

    This step comments out the conditional header and de-indents the function body so
    the function is available unconditionally at module level — matching MicroPython's
    behaviour where these functions exist on all supported platforms.

    Only blocks whose entire non-blank content consists of ``@mp_available``-decorated
    functions are promoted; other platform-conditional blocks are left untouched.
    """
    for module in ["os"]:
        candidates = [
            folder / module / "__init__.pyi",
            folder / module / f"{module}.pyi",
            folder / f"{module}.pyi",
        ]
        file_path = next((p for p in candidates if p.exists()), None)
        if file_path is None:
            continue

        lines = file_path.read_text(encoding="utf-8").splitlines(keepends=True)
        new_lines: list[str] = []
        i = 0
        n_promoted = 0

        while i < len(lines):
            line = lines[i]
            # Detect a top-level (unindented) platform conditional
            if re.match(r"^if sys\.platform.*:", line):
                # Collect all lines that belong to this block (indented or blank)
                j = i + 1
                block: list[str] = []
                while j < len(lines):
                    bl = lines[j]
                    if bl.rstrip() == "" or bl.startswith("    "):
                        block.append(bl)
                        j += 1
                    else:
                        break

                block_text = "".join(block)
                has_mp_available = "@mp_available" in block_text
                # Only promote blocks where every def is immediately preceded by @mp_available
                non_blank = [bl for bl in block if bl.rstrip()]
                has_undecorated_def = any(
                    bl.lstrip().startswith("def ") and (k == 0 or not non_blank[k - 1].lstrip().startswith("@mp_available"))
                    for k, bl in enumerate(non_blank)
                )
                if has_mp_available and not has_undecorated_def:
                    # Comment out the conditional header and de-indent the block
                    new_lines.append(f"# {line}")
                    for bl in block:
                        if bl.startswith("    "):
                            new_lines.append(bl[4:])  # remove one level of indentation
                        else:
                            new_lines.append(bl)
                    n_promoted += 1
                    i = j
                else:
                    new_lines.append(line)
                    new_lines.extend(block)
                    i = j
            else:
                new_lines.append(line)
                i += 1

        if n_promoted:
            file_path.write_text("".join(new_lines), encoding="utf-8")
            log.info(f"Promoted {n_promoted} @mp_available block(s) from platform conditionals in {module}")


def add_type_ignore(folder: Path):
    """Add type ignores to some of the lines in the _typeshed stubs."""
    n = 0
    for module, patterns in TYPE_IGNORES:
        file_path = folder / module / "__init__.pyi"
        if not file_path.exists():
            file_path = folder / f"{module}.pyi"
            if not file_path.exists():
                continue
        with open(file_path, "r") as f:
            content = f.readlines()
        with open(file_path, "w") as f:
            for line in content:
                _line = line.rstrip("\n")
                for ignore in patterns:
                    if ignore in _line and not _line.endswith("# type: ignore"):
                        f.write(f"{_line}  # type: ignore\n")
                        n += 1
                        break
                else:
                    f.write(line)
    log.info(f"Added {n} type ignores to {folder}")


def comment_out_lines(folder: Path):
    """Comment out configured lines in the generated stub modules."""
    n = 0
    for mod, lines in COMMENT_OUT_LINES:
        file_path = folder / mod / "__init__.pyi"
        if not file_path.exists():
            file_path = folder / f"{mod}.pyi"
            if not file_path.exists():
                continue
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.readlines()
        with open(file_path, "w", encoding="utf-8") as f:
            for line in content:
                _line = line.rstrip("\n")
                for ignore in lines:
                    if ignore in _line and not _line.startswith("#"):
                        f.write(f"# {line}")
                        n += 1
                        break
                else:
                    f.write(line)
    log.info(f"Commented out {n} lines in {folder}")


def change_lines(folder: Path):
    """used to make changes to the names of functions in the stdlib stubs to hide the
    existance of CPython apis that do not exists in MicroPython.
    todo: replace functionality by libcst codemod for a more robust implementation
    """
    n = 0
    for mod, lines in CHANGE_LINES:
        file_path = folder / mod / "__init__.pyi"
        if not file_path.exists():
            file_path = folder / f"{mod}.pyi"
            if not file_path.exists():
                continue
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.readlines()
        with open(file_path, "w", encoding="utf-8") as f:
            for line in content:
                _line = line
                for old, new in lines:
                    if old in _line:
                        line = line.replace(old, new)
                        n += 1
                f.write(line)


def patch_sys_implementation(dist_stdlib_path: Path):
    """Patch sys.implementation typing to align with MicroPython runtime behavior."""
    sys_stub = dist_stdlib_path / "stdlib/sys/__init__.pyi"
    if not sys_stub.exists():
        log.warning(f"Could not patch sys.implementation, file not found: {sys_stub}")
        return

    content = sys_stub.read_text(encoding="utf-8")
    replacement = (
        "class _implementation:\n"
        "    name: str\n"
        "    version: tuple[int, int, int, str]\n"
        "    _machine: str\n"
        "    _mpy: int\n"
        "    _build: str\n"
        "    _thread: str\n"
        "    hexversion: int\n"
        "    cache_tag: str\n"
        "    # Define __getattr__, as the documentation states:\n"
        "    # > sys.implementation may contain additional attributes specific to the Python implementation.\n"
        "    # > These non-standard attributes must start with an underscore, and are not described here.\n"
        "    def __getattr__(self, name: str) -> Any: ..."
    )
    patched, n = re.subn(
        r"class _implementation:\n(?:    .*\n)+?    def __getattr__\(self, name: str\) -> Any: \.\.\.",
        replacement,
        content,
        count=1,
        flags=re.MULTILINE,
    )

    if n:
        sys_stub.write_text(patched, encoding="utf-8")
        log.info("Patched stdlib/sys/__init__.pyi for MicroPython sys.implementation")


def patch_sys_print_exception(dist_stdlib_path: Path) -> None:
    """Limit sys.print_exception destinations to MicroPython-compatible text streams."""
    sys_stub = dist_stdlib_path / "stdlib/sys/__init__.pyi"
    if not sys_stub.exists():
        log.warning(f"Could not patch sys.print_exception, file not found: {sys_stub}")
        return

    content = sys_stub.read_text(encoding="utf-8")
    patched = content.replace("IOBase_mp | SupportsWrite[str]", "IOBase_mp | TextIO")
    patched = patched.replace("from _typeshed import Incomplete, SupportsWrite,", "from _typeshed import Incomplete,")
    if patched != content:
        sys_stub.write_text(patched, encoding="utf-8")
        log.info("Patched stdlib/sys/__init__.pyi for MicroPython sys.print_exception")


def patch_micropython_builtins(reference_path: Path, dist_stdlib_path: Path):
    """Expose MicroPython-specific names through the custom stdlib builtins module."""
    builtins_stub = dist_stdlib_path / "stdlib/builtins.pyi"
    source_stub = reference_path / "_mpy_shed/_mpy_builtins.pyi"
    if not builtins_stub.exists():
        log.warning(f"Could not patch MicroPython builtins, file not found: {builtins_stub}")
        return
    if not source_stub.exists():
        raise FileNotFoundError(f"MicroPython builtins source not found: {source_stub}")

    content = builtins_stub.read_text(encoding="utf-8")
    source = source_stub.read_text(encoding="utf-8")
    match = re.search(r"# BEGIN: BUILTINS\n(?P<declarations>.*?)# END: BUILTINS", source, flags=re.DOTALL)
    if match is None:
        raise RuntimeError(f"MicroPython builtins declaration block not found: {source_stub}")

    declarations = match.group("declarations").rstrip()
    changed = False
    if declarations not in content:
        marker = "class object:"
        if marker not in content:
            raise RuntimeError("Could not locate object class in stdlib/builtins.pyi")
        content = content.replace(marker, f"{declarations}\n\n{marker}", 1)
        changed = True

    bytes_format = "    def format(self, *args: object, **kwargs: object) -> bytes: ..."
    if bytes_format not in content:
        match = re.search(r"^class bytes(?:\([^\n]*\))?:", content, flags=re.MULTILINE)
        if match is None:
            raise RuntimeError("Could not locate bytes class in stdlib/builtins.pyi")
        content = content[: match.end()] + f"\n{bytes_format}" + content[match.end() :]
        changed = True

    if changed:
        builtins_stub.write_text(content, encoding="utf-8")
        log.info("Patched stdlib/builtins.pyi for MicroPython-specific builtins")


def patch_micropython_codec_signatures(dist_stdlib_path: Path, version: str) -> None:
    """Update built-in codec signatures for MicroPython 1.29 and later.

    Patch constructor overloads and str.encode, bytes.decode, and bytearray.decode
    in the distribution's stdlib/builtins.pyi. Older versions are unchanged.
    """
    parsed_version = Version(clean_version(version, drop_v=True))
    if Version(parsed_version.base_version) < Version("1.29.0"):
        return

    builtins_stub = dist_stdlib_path / "stdlib" / "builtins.pyi"
    source = builtins_stub.read_text(encoding="utf-8")
    module = cst.parse_module(source)
    has_literal = any(
        isinstance(statement, cst.SimpleStatementLine)
        and any(
            isinstance(item, cst.ImportFrom)
            and isinstance(item.module, cst.Name)
            and item.module.value == "typing_extensions"
            and isinstance(item.names, (tuple, list))
            and any(
                isinstance(alias.name, cst.Name)
                and alias.name.value == "Literal"
                and (alias.asname is None or (isinstance(alias.asname.name, cst.Name) and alias.asname.name.value == "Literal"))
                for alias in item.names
            )
            for item in statement.body
        )
        for statement in module.body
    )
    if not has_literal:
        raise RuntimeError("Cannot patch builtins codec signatures: typing_extensions.Literal is not imported")

    encodings = 'Literal["utf-8", "utf8", "ascii"]'
    targets = {
        "str": ("encode", "bytes", "__new__", f"cls, object: ReadableBuffer, encoding: {encodings}, errors: str = ..., /"),
        "bytes": ("decode", "str", "__new__", f"cls, string: str, encoding: {encodings}, errors: str = ..., /"),
        "bytearray": ("decode", "str", "__init__", "self, string: str, encoding: str, errors: str = ..., /"),
    }
    body = list(module.body)
    for class_name, (method_name, return_type, constructor, constructor_params) in targets.items():
        classes = [node for node in body if isinstance(node, cst.ClassDef) and node.name.value == class_name]
        if len(classes) != 1 or not isinstance(classes[0].body, cst.IndentedBlock):
            raise RuntimeError(f"Cannot patch {class_name}.{method_name}: expected one class with an indented body")
        target_class = classes[0]
        methods = [node for node in target_class.body.body if isinstance(node, cst.FunctionDef) and node.name.value == method_name]
        if len(methods) != 1 or methods[0].decorators:
            raise RuntimeError(f"Cannot patch {class_name}.{method_name}: expected one undecorated method")
        signature = cst.parse_statement(
            f'def {method_name}(self, encoding: {encodings} = "utf-8", errors: str = "strict", /) -> {return_type}: ...\n'
        )
        assert isinstance(signature, cst.FunctionDef)
        method = methods[0]
        patched_method = method.with_changes(params=signature.params, returns=signature.returns)
        constructors = [node for node in target_class.body.body if isinstance(node, cst.FunctionDef) and node.name.value == constructor]
        codec_overloads = [
            node
            for node in constructors
            if any(param.name.value == "encoding" for param in (*node.params.posonly_params, *node.params.params))
        ]
        if len(codec_overloads) != 1:
            raise RuntimeError(f"Cannot patch {class_name}.{constructor}: expected one constructor with an encoding parameter")
        constructor_signature = cst.parse_statement(f"def {constructor}({constructor_params}): ...\n")
        assert isinstance(constructor_signature, cst.FunctionDef)
        class_body = []
        for node in target_class.body.body:
            if node is method:
                node = patched_method
            elif node is codec_overloads[0]:
                node = codec_overloads[0].with_changes(params=constructor_signature.params)
            elif class_name == "str" and isinstance(node, cst.FunctionDef) and node in constructors and node.params.params:
                node = node.with_changes(
                    params=node.params.with_changes(posonly_params=(*node.params.posonly_params, *node.params.params), params=())
                )
            class_body.append(node)
        body[body.index(target_class)] = target_class.with_changes(body=target_class.body.with_changes(body=class_body))

    patched = module.with_changes(body=body).code
    if patched != source:
        builtins_stub.write_text(patched, encoding="utf-8")
        log.info("Patched stdlib/builtins.pyi codec signatures")


def remove_unsupported_builtin_methods(dist_stdlib_path: Path, version: str) -> None:
    """Remove CPython-only methods for the audited MicroPython versions."""
    if Version(Version(clean_version(version, drop_v=True)).base_version) < Version("1.29.0"):
        return

    stub = dist_stdlib_path / "stdlib" / "builtins.pyi"
    source = stub.read_text(encoding="utf-8")
    module = cst.parse_module(source)
    targets = {"int": {"bit_length"}, "str": {"ljust", "rjust"}}
    body = list(module.body)
    for name, methods in targets.items():
        classes = [node for node in body if isinstance(node, cst.ClassDef) and node.name.value == name]
        if len(classes) != 1 or not isinstance(classes[0].body, cst.IndentedBlock):
            raise RuntimeError(f"Cannot prune builtins.{name}: expected one class with an indented body")
        cls = classes[0]
        body[body.index(cls)] = cls.with_changes(
            body=cls.body.with_changes(
                body=[node for node in cls.body.body if not isinstance(node, cst.FunctionDef) or node.name.value not in methods]
            )
        )
    patched = module.with_changes(body=body).code
    if patched != source:
        stub.write_text(patched, encoding="utf-8")
        log.info("Removed unsupported MicroPython builtin methods")


def patch_micropython_sequence_operations(dist_stdlib_path: Path, version: str) -> None:
    """Model the supported slice assignments and array deletion in MicroPython 1.29+."""
    if Version(Version(clean_version(version, drop_v=True)).base_version) < Version("1.29.0"):
        return

    list_slice_rhs = "list[_T] | tuple[_T, ...]"
    targets = {
        "builtins": {"list": list_slice_rhs, "bytearray": "bytes | bytearray | memoryview[int] | _array[int]"},
        "typing": {"MutableSequence": list_slice_rhs},
        "array": {"array": None},
    }
    for module_name, classes in targets.items():
        stub = dist_stdlib_path / "stdlib" / f"{module_name}.pyi"
        source = stub.read_text(encoding="utf-8")
        module = cst.parse_module(source)
        body = list(module.body)
        for class_name, slice_rhs in classes.items():
            matches = [node for node in body if isinstance(node, cst.ClassDef) and node.name.value == class_name]
            if len(matches) != 1 or not isinstance(matches[0].body, cst.IndentedBlock):
                raise RuntimeError(f"Cannot patch {module_name}.{class_name}: expected one class with an indented body")
            cls = matches[0]
            class_body = list(cls.body.body)
            if slice_rhs is not None:
                overloads = []
                for node in class_body:
                    if not isinstance(node, cst.FunctionDef) or node.name.value != "__setitem__":
                        continue
                    params = (*node.params.posonly_params, *node.params.params)
                    if (
                        len(params) == 3
                        and params[1].annotation is not None
                        and isinstance(params[1].annotation.annotation, cst.Name)
                        and params[1].annotation.annotation.value == "slice"
                    ):
                        overloads.append(node)
                if len(overloads) != 1:
                    raise RuntimeError(f"Cannot patch {class_name}.__setitem__: expected one slice overload")
                method = overloads[0]
                params = method.params
                rhs = cst.Annotation(cst.parse_expression(slice_rhs))
                if params.params:
                    params = params.with_changes(params=[*params.params[:-1], params.params[-1].with_changes(annotation=rhs)])
                else:
                    params = params.with_changes(
                        posonly_params=[*params.posonly_params[:-1], params.posonly_params[-1].with_changes(annotation=rhs)]
                    )
                class_body[class_body.index(method)] = method.with_changes(params=params)

            bases = list(cls.bases)
            if class_name in {"array", "bytearray"}:
                # Sequence retains the read API without inheriting MutableSequence.__delitem__.
                for i, base in enumerate(bases):
                    value = base.value
                    if isinstance(value, cst.Subscript) and isinstance(value.value, cst.Name):
                        if value.value.value in {"MutableSequence", "Sequence"}:
                            bases[i] = base.with_changes(value=value.with_changes(value=cst.Name("Sequence")))
                            break
                else:
                    raise RuntimeError(f"Cannot patch {class_name} deletion: expected a sequence base")
                class_body = [node for node in class_body if not isinstance(node, cst.FunctionDef) or node.name.value != "__delitem__"]
            body[body.index(cls)] = cls.with_changes(body=cls.body.with_changes(body=class_body), bases=bases)

        patched = module.with_changes(body=body)
        context = CodemodContext()
        if module_name == "builtins":
            AddImportsVisitor.add_needed_import(context, "array", "array", asname="_array")
            patched = AddImportsVisitor(context).transform_module(patched)
        elif module_name == "array":
            AddImportsVisitor.add_needed_import(context, "collections.abc", "Sequence")
            RemoveImportsVisitor.remove_unused_import(context, "typing", "MutableSequence")
            RemoveImportsVisitor.remove_unused_import(context, "collections.abc", "MutableSequence")
            patched = AddImportsVisitor(context).transform_module(patched)
            patched = RemoveImportsVisitor(context).transform_module(patched)
        result = patched.code
        if result != source:
            stub.write_text(result, encoding="utf-8")
            log.info(f"Patched stdlib/{module_name}.pyi for MicroPython sequence operations")


def patch_micropython_runtime_interfaces(dist_stdlib_path: Path, version: str) -> None:
    """Align dict views, rsplit, module attributes, and exceptions with MicroPython."""
    if Version(Version(clean_version(version, drop_v=True)).base_version) < Version("1.29.0"):
        return

    def drop_members(body: cst.IndentedBlock, names: set[str]) -> list[cst.BaseStatement]:
        """Remove named methods and attributes, including those in simple guards."""
        members = []
        for node in body.body:
            if isinstance(node, cst.FunctionDef) and node.name.value in names:
                continue
            if isinstance(node, cst.If) and node.orelse is None and isinstance(node.body, cst.IndentedBlock):
                remaining = drop_members(node.body, names)
                if not remaining:
                    continue
                node = node.with_changes(body=node.body.with_changes(body=remaining))
            if isinstance(node, cst.SimpleStatementLine) and len(node.body) == 1:
                member = node.body[0]
                if isinstance(member, cst.AnnAssign) and isinstance(member.target, cst.Name) and member.target.value in names:
                    continue
            members.append(node)
        return members

    def patch_view(cls: cst.ClassDef, body: cst.IndentedBlock) -> cst.ClassDef:
        """Model typing views as collections without unsupported set operators."""
        operators = {"__and__", "__or__", "__sub__", "__xor__", "__rand__", "__ror__", "__rsub__", "__rxor__", "__reversed__"}
        return cls.with_changes(
            bases=[
                base.with_changes(value=value.with_changes(value=cst.Name("Collection")))
                if isinstance(value := base.value, cst.Subscript)
                and isinstance(value.value, cst.Name)
                and value.value.value == "AbstractSet"
                else base
                for base in cls.bases
            ],
            body=body.with_changes(body=drop_members(body, operators)),
        )

    def patch_dict_view(cls: cst.ClassDef, body: cst.IndentedBlock) -> cst.ClassDef:
        """Remove unsupported members from concrete dictionary views."""
        return cls.with_changes(body=body.with_changes(body=drop_members(body, {"isdisjoint", "mapping"})))

    def patch_split(cls: cst.ClassDef, body: cst.IndentedBlock) -> cst.ClassDef:
        """Make the parameters of every str.rsplit overload positional-only."""
        methods = [node for node in body.body if isinstance(node, cst.FunctionDef) and node.name.value == "rsplit"]
        if not methods:
            raise RuntimeError("Cannot patch str.rsplit: no overloads found")
        replacements: dict[cst.BaseStatement, cst.BaseStatement] = {
            node: node.with_changes(
                params=node.params.with_changes(posonly_params=(*node.params.posonly_params, *node.params.params), params=())
            )
            for node in methods
        }
        return cls.with_changes(body=body.with_changes(body=[replacements.get(node, node) for node in body.body]))

    def patch_exception(cls: cst.ClassDef, body: cst.IndentedBlock) -> cst.ClassDef:
        """Remove CPython exception attributes and expose MicroPython's value and errno properties."""
        members = drop_members(body, {"__cause__", "__context__", "__suppress_context__", "value", "errno"})
        if cls.name.value == "BaseException":
            members[:0] = [cst.parse_statement(f"@property\ndef {name}(self) -> object: ...\n") for name in ("value", "errno")]
        if not members:
            return cls.with_changes(body=cst.SimpleStatementSuite(body=[cst.Expr(cst.Ellipsis())]))
        return cls.with_changes(body=body.with_changes(body=members))

    def patch_module_type(cls: cst.ClassDef, body: cst.IndentedBlock) -> cst.ClassDef:
        """Declare ModuleType.__path__ as a string rather than a sequence."""
        members = []
        count = 0
        for node in body.body:
            if isinstance(node, cst.SimpleStatementLine) and len(node.body) == 1:
                member = node.body[0]
                if isinstance(member, cst.AnnAssign) and isinstance(member.target, cst.Name) and member.target.value == "__path__":
                    node = node.with_changes(
                        body=[member.with_changes(annotation=member.annotation.with_changes(annotation=cst.Name("str")))]
                    )
                    count += 1
            members.append(node)
        if count != 1:
            raise RuntimeError("Cannot patch ModuleType.__path__: expected one declaration")
        return cls.with_changes(body=body.with_changes(body=members))

    transforms: dict[str, dict[str, Callable[[cst.ClassDef, cst.IndentedBlock], cst.ClassDef]]] = {
        "typing.pyi": {"KeysView": patch_view, "ItemsView": patch_view},
        "_collections_abc.pyi": {"dict_keys": patch_dict_view, "dict_items": patch_dict_view},
        "types.pyi": {"ModuleType": patch_module_type},
        "builtins.pyi": {
            "str": patch_split,
            "BaseException": patch_exception,
            "StopIteration": patch_exception,
            "StopAsyncIteration": patch_exception,
            "OSError": patch_exception,
        },
    }
    for filename, classes in transforms.items():
        stub = dist_stdlib_path / "stdlib" / filename
        source = stub.read_text(encoding="utf-8")
        module = cst.parse_module(source)
        members = list(module.body)
        for name, transform in classes.items():
            matches = [node for node in module.body if isinstance(node, cst.ClassDef) and node.name.value == name]
            if len(matches) != 1:
                raise RuntimeError(f"Cannot patch {filename}: expected one {name} class")
            cls = matches[0]
            if isinstance(cls.body, cst.IndentedBlock):
                members[members.index(cls)] = transform(cls, cls.body)
            elif name not in {"StopIteration", "StopAsyncIteration"}:
                raise RuntimeError(f"Cannot patch {filename}:{name}: expected an indented body")
        patched = module.with_changes(body=members)
        if filename == "types.pyi":
            context = CodemodContext()
            RemoveImportsVisitor.remove_unused_import(context, "collections.abc", "MutableSequence")
            patched = RemoveImportsVisitor(context).transform_module(patched)
        result = patched.code
        if result != source:
            stub.write_text(result, encoding="utf-8")
            log.info(f"Patched stdlib/{filename} for MicroPython runtime interfaces")

    sys_stub = dist_stdlib_path / "stdlib" / "sys" / "__init__.pyi"
    source = sys_stub.read_text(encoding="utf-8")
    patched, count = re.subn(r"^(std(?:in|out|err)): (?!Final\[)([^#\n]+)$", r"\1: Final[\2]", source, flags=re.MULTILINE)
    if len(re.findall(r"^std(?:in|out|err): Final\[", patched, flags=re.MULTILINE)) != 3:
        raise RuntimeError("Cannot make sys standard streams read-only: expected stdin, stdout, and stderr declarations")
    if count:
        patched = re.sub(
            r"^# TextIO is used instead of more specific types for the standard streams,\n(?:#[^\n]*\n)+",
            "",
            patched,
            flags=re.MULTILINE,
        )
        sys_stub.write_text(patched, encoding="utf-8")
        log.info("Marked MicroPython sys standard streams as read-only")


def patch_micropython_oserror_subclasses(dist_stdlib_path: Path, version: str) -> None:
    """Remove CPython-only OSError subclasses and repair dependent re-exports."""
    if Version(Version(clean_version(version, drop_v=True)).base_version) < Version("1.29.0"):
        return

    stdlib = dist_stdlib_path / "stdlib"
    builtins_stub = stdlib / "builtins.pyi"
    source = builtins_stub.read_text(encoding="utf-8")
    module = cst.parse_module(source)
    unsupported = {
        "BlockingIOError",
        "BrokenPipeError",
        "ChildProcessError",
        "ConnectionAbortedError",
        "ConnectionError",
        "ConnectionRefusedError",
        "ConnectionResetError",
        "FileExistsError",
        "FileNotFoundError",
        "InterruptedError",
        "IsADirectoryError",
        "NotADirectoryError",
        "PermissionError",
        "ProcessLookupError",
        "TimeoutError",
    }
    patched = module.with_changes(
        body=[node for node in module.body if not isinstance(node, cst.ClassDef) or node.name.value not in unsupported]
    ).code
    if patched != source:
        builtins_stub.write_text(patched, encoding="utf-8")
        log.info("Removed CPython-only OSError subclasses from stdlib/builtins.pyi")

    class RemoveBlockingIOErrorExport(cst.CSTTransformer):
        def leave_Assign(self, original_node: cst.Assign, updated_node: cst.Assign) -> cst.Assign:
            """Remove BlockingIOError from literal __all__ assignments."""
            value = updated_node.value
            if isinstance(value, (cst.List, cst.Tuple)) and any(
                isinstance(target.target, cst.Name) and target.target.value == "__all__" for target in updated_node.targets
            ):
                elements = [
                    element
                    for element in value.elements
                    if not (
                        isinstance(element, cst.Element)
                        and isinstance(element.value, cst.SimpleString)
                        and element.value.evaluated_value == "BlockingIOError"
                    )
                ]
                return updated_node.with_changes(value=value.with_changes(elements=elements))
            return updated_node

    io_stub = stdlib / "io.pyi"
    source = io_stub.read_text(encoding="utf-8")
    module = cst.parse_module(source).visit(RemoveBlockingIOErrorExport())
    context = CodemodContext()
    RemoveImportsVisitor.remove_unused_import(context, "_io", "BlockingIOError", asname="BlockingIOError")
    patched = RemoveImportsVisitor(context).transform_module(module).code
    if patched != source:
        io_stub.write_text(patched, encoding="utf-8")
        log.info("Removed the CPython-only io.BlockingIOError re-export")

    asyncio_exceptions = stdlib / "asyncio" / "exceptions.pyi"
    source = asyncio_exceptions.read_text(encoding="utf-8")
    cpython_timeout = (
        "if sys.version_info >= (3, 11):\n"
        "    from builtins import TimeoutError as TimeoutError\n"
        "else:\n"
        "    class TimeoutError(Exception): ...\n"
    )
    micropython_timeout = "from .core import TimeoutError as TimeoutError\n"
    if cpython_timeout in source:
        asyncio_exceptions.write_text(source.replace(cpython_timeout, micropython_timeout, 1), encoding="utf-8")
        log.info("Re-exported MicroPython's asyncio.core.TimeoutError")
    elif micropython_timeout not in source:
        raise RuntimeError("Cannot patch asyncio.TimeoutError: expected the typeshed declaration or MicroPython re-export")


def patch_micropython_io(dist_stdlib_path: Path):
    """Restore stream inheritance lost when docstub-only classes are merged."""
    io_stub = dist_stdlib_path / "stdlib/io.pyi"
    if not io_stub.exists():
        log.warning(f"Could not patch MicroPython io, file not found: {io_stub}")
        return

    content = io_stub.read_text(encoding="utf-8")
    replacements = {
        "class StringIO:": "class StringIO(IOBase_mp):",
        "class BytesIO:": "class BytesIO(IOBase_mp):",
    }
    changed = False
    for declaration, replacement in replacements.items():
        if replacement in content:
            continue
        if declaration not in content:
            raise RuntimeError(f"Could not locate {declaration} in stdlib/io.pyi")
        content = content.replace(declaration, replacement, 1)
        changed = True

    methods = {
        "class StringIO(IOBase_mp):": (
            "    def getvalue(self) -> str: ...\n"
            "    def read(self, size: int | None = -1, /) -> str: ...\n"
            "    def write(self, s: str, /) -> int: ..."
        ),
        "class BytesIO(IOBase_mp):": (
            "    def getvalue(self) -> bytes: ...\n"
            "    def read(self, size: int | None = -1, /) -> bytes: ...\n"
            "    def write(self, b: AnyReadableBuf, /) -> int: ..."
        ),
    }
    for declaration, method in methods.items():
        if method in content:
            continue
        content = content.replace(declaration, f"{declaration}\n{method}", 1)
        changed = True

    for class_name in ("StringIO", "BytesIO"):
        reexport = f"from _io import (\n    {class_name} as {class_name},\n)\n"
        if reexport in content:
            content = content.replace(reexport, "", 1)
            changed = True

    if changed:
        io_stub.write_text(content, encoding="utf-8")
        log.info("Patched stdlib/io.pyi to restore MicroPython stream inheritance")


def patch_micropython_ssl_context(dist_stdlib_path: Path) -> None:
    """Align the typeshed SSLContext constructor with MicroPython."""
    ssl_stub = dist_stdlib_path / "stdlib" / "ssl.pyi"
    if not ssl_stub.exists():
        log.warning(f"Could not patch SSLContext, file not found: {ssl_stub}")
        return

    source = ssl_stub.read_text(encoding="utf-8")
    module = cst.parse_module(source)
    classes = [node for node in module.body if isinstance(node, cst.ClassDef) and node.name.value == "SSLContext"]
    if len(classes) != 1 or not isinstance(classes[0].body, cst.IndentedBlock):
        raise RuntimeError("Cannot patch SSLContext.__new__: expected one SSLContext class with an indented body")

    signature = cst.parse_statement("def __new__(cls, protocol: int, /) -> Self: ...\n")
    assert isinstance(signature, cst.FunctionDef)

    class PatchConstructor(cst.CSTTransformer):
        def __init__(self) -> None:
            """Track class nesting and the number of constructors patched."""
            self.depth = 0
            self.count = 0

        def visit_ClassDef(self, node: cst.ClassDef) -> bool:
            """Visit the SSLContext body without descending into nested classes."""
            self.depth += 1
            return self.depth == 1

        def leave_ClassDef(self, original_node: cst.ClassDef, updated_node: cst.ClassDef) -> cst.ClassDef:
            """Restore the enclosing class depth after visiting a class."""
            self.depth -= 1
            return updated_node

        def visit_FunctionDef(self, node: cst.FunctionDef) -> bool:
            """Skip function bodies; only declarations can be patched."""
            return False

        def leave_FunctionDef(self, original_node: cst.FunctionDef, updated_node: cst.FunctionDef) -> cst.FunctionDef:
            """Require a positional protocol argument on SSLContext constructors."""
            if self.depth == 1 and original_node.name.value == "__new__":
                self.count += 1
                obsolete_comments = {
                    "# Using the default (None) for the `protocol` parameter is deprecated,",
                    "# but there isn't a good way of marking that in the stub unless/until PEP 702 is accepted",
                }
                leading_lines = [
                    line for line in updated_node.leading_lines if line.comment is None or line.comment.value not in obsolete_comments
                ]
                difference = "# Unlike CPython, MicroPython requires a positional protocol argument."
                if self.count == 1 and not any(line.comment and line.comment.value == difference for line in leading_lines):
                    leading_lines.append(cst.EmptyLine(comment=cst.Comment(difference)))
                return updated_node.with_changes(params=signature.params, leading_lines=leading_lines)
            return updated_node

    patcher = PatchConstructor()
    patched_class = classes[0].visit(patcher)
    if not patcher.count:
        raise RuntimeError("Cannot patch SSLContext.__new__: no constructor found")
    patched = module.with_changes(body=[patched_class if node is classes[0] else node for node in module.body]).code
    if patched != source:
        ssl_stub.write_text(patched, encoding="utf-8")
        log.info("Patched stdlib/ssl.pyi SSLContext constructor")


def patch_asyncio_support(reference_path: Path, dist_stdlib_path: Path):
    """Ensure asyncio resolves Task/Future from MicroPython's private _asyncio module."""
    stdlib_path = dist_stdlib_path / "stdlib"
    asyncio_init = stdlib_path / "asyncio/__init__.pyi"
    private_asyncio = stdlib_path / "_asyncio.pyi"
    reference_asyncio = reference_path / "micropython/_asyncio/__init__.pyi"

    if reference_asyncio.exists():
        private_asyncio.write_text(reference_asyncio.read_text(encoding="utf-8"), encoding="utf-8")
        log.info("Wrote stdlib/_asyncio.pyi from reference/micropython/_asyncio/__init__.pyi")
    else:
        log.warning("reference/micropython/_asyncio/__init__.pyi not found; skipped _asyncio overlay")

    if not asyncio_init.exists():
        log.warning(f"Could not patch asyncio __init__, file not found: {asyncio_init}")
        return

    init_content = asyncio_init.read_text(encoding="utf-8")
    marker = "from .tasks import *"
    task_alias = "from .tasks import Task as Task"
    if marker in init_content and task_alias not in init_content:
        init_content = init_content.replace(marker, f"{marker}\n{task_alias}", 1)
        asyncio_init.write_text(init_content, encoding="utf-8")
        log.info("Patched stdlib/asyncio/__init__.pyi to re-export Task")


def apply_micropython_patches(reference_path: Path, dist_stdlib_path: Path, version: str):
    """Apply deterministic MicroPython-specific patches after stdlib generation."""
    patch_micropython_builtins(reference_path, dist_stdlib_path)
    patch_micropython_codec_signatures(dist_stdlib_path, version)
    remove_unsupported_builtin_methods(dist_stdlib_path, version)
    patch_micropython_sequence_operations(dist_stdlib_path, version)
    patch_micropython_runtime_interfaces(dist_stdlib_path, version)
    patch_micropython_oserror_subclasses(dist_stdlib_path, version)
    patch_micropython_io(dist_stdlib_path)
    patch_micropython_ssl_context(dist_stdlib_path)
    patch_sys_implementation(dist_stdlib_path)
    patch_sys_print_exception(dist_stdlib_path)
    patch_asyncio_support(reference_path, dist_stdlib_path)


def update_typing_pyi(
    rootpath: Path,
    dist_stdlib_path: Path,
):
    """
    patch updates into typing.pyi
    - allow MicroPython IO.readinto and IO.write overloads
    """
    typing_stub = dist_stdlib_path / "stdlib/typing.pyi"
    tsk = enrich_file(
        rootpath / "reference/stdlib/typing.pyi",
        typing_stub,
        diff=True,
        write_back=True,
        copy_params=True,
        copy_docstr=True,
    )
    next(tsk)

    content = typing_stub.read_text(encoding="utf-8")
    readinto = "    def readinto(self: IO[bytes], buffer: WriteableBuffer, max_len: int = ..., /) -> int | None: ..."
    if readinto not in content:
        marker = "    @abstractmethod\n    def readable(self) -> bool: ..."
        replacement = f"    @abstractmethod\n{readinto}\n{marker}"
        if marker not in content:
            raise RuntimeError("Could not add MicroPython IO.readinto overload to typing.pyi")
        typing_stub.write_text(content.replace(marker, replacement, 1), encoding="utf-8")
        log.info("Patched stdlib/typing.pyi for MicroPython IO.readinto")


def find_boardstub_path(stubs_path: Path, flat_version: str) -> Optional[Path]:
    """
    Find a firmware board stub folder for the given version.

    Looks for any ``micropython-{flat_version}-{port}-{board}`` folder in the stubs
    directory, skipping the ``-docstubs``, ``-frozen`` and ``-merged`` variants.
    An ``ESP32_GENERIC`` board is preferred for stability, otherwise the first match
    (sorted) is returned.
    """
    skip_suffixes = ("-docstubs", "-frozen", "-merged")
    candidates = sorted(
        folder for folder in stubs_path.glob(f"micropython-{flat_version}-*") if folder.is_dir() and not folder.name.endswith(skip_suffixes)
    )
    if not candidates:
        return None
    preferred = next((c for c in candidates if c.name.endswith("esp32-ESP32_GENERIC")), None)
    return preferred or candidates[0]


def read_expected_typeshed_commit(dist_stdlib_path: Path) -> Optional[str]:
    """Read the pinned typeshed commit hash from typeshed_commit.txt, if present."""
    commit_file = dist_stdlib_path / "typeshed_commit.txt"
    if not commit_file.exists():
        return None
    for line in commit_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            return line
    return None


def ensure_typeshed_commit(typeshed_path: Path, expected_commit: Optional[str]):
    """
    Ensure the typeshed repo is checked out at the expected commit hash.

    If no expected commit is known, nothing is changed. If the current HEAD does
    not match the expected commit, the expected commit is checked out (fetching
    from origin first if it is not available locally).
    """
    if not expected_commit:
        log.warning("No pinned typeshed commit hash found; using the current checkout")
        return
    current_commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=typeshed_path, text=True).strip()
    if current_commit == expected_commit:
        log.info(f"typeshed repo is at the expected commit {expected_commit}")
        return
    log.warning(f"typeshed repo is at {current_commit}, expected {expected_commit}; checking out expected commit")
    try:
        subprocess.check_call(["git", "checkout", expected_commit], cwd=typeshed_path)
    except subprocess.CalledProcessError:
        log.info("Expected commit not found locally; fetching from origin")
        subprocess.check_call(["git", "fetch", "origin"], cwd=typeshed_path)
        subprocess.check_call(["git", "checkout", expected_commit], cwd=typeshed_path)


def clone_typeshed(typeshed_path: Path, expected_commit: Optional[str]):
    """
    Clone the typeshed repo if it is not already present and check out the expected commit.

    If the repo already exists, only the commit is verified/checked out.
    """
    if typeshed_path.exists():
        log.info(f"typeshed repo already present at {typeshed_path}")
    else:
        log.info(f"Cloning typeshed into {typeshed_path}")
        typeshed_path.parent.mkdir(parents=True, exist_ok=True)
        subprocess.check_call(["git", "clone", "https://github.com/python/typeshed.git", str(typeshed_path)])
    ensure_typeshed_commit(typeshed_path, expected_commit)


def update_stdlib_from_typeshed(dist_stdlib_path: Path, typeshed_path: Path):
    """
    Update the standard library from the typeshed folder.

    Args:
        dist_stdlib_path (Path): The path to the destination stdlib folder.
        typeshed_path (Path): The path to the typeshed folder.
    """
    pkg_stdlib_path = dist_stdlib_path / "stdlib"
    # Clear the stdlib folder
    log.info("Clean up the stdlib folder")
    shutil.rmtree(pkg_stdlib_path, ignore_errors=True)
    time.sleep(1)

    log.info("Copy the typeshed folder to the stdlib")
    shutil.copytree(typeshed_path / "stdlib", pkg_stdlib_path, dirs_exist_ok=True)

    # get the commit hash of typeshed and save it to a file
    log.info("Save typeshed commit hash to file")
    typeshed_commit_hash = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=typeshed_path)
    with open(dist_stdlib_path / "typeshed_commit.txt", "w") as f:
        f.write("# This file contains the commit hash of typeshed used to generate the stubs\n")
        f.write(f"# https://github.com/python/typeshed/tree/{typeshed_commit_hash.decode('utf-8')}\n")
        f.write(f"{typeshed_commit_hash.decode('utf-8')}\n")

    log.info("Clean up extraneous folders from stdlib")
    for fldr in pkg_stdlib_path.glob("*"):
        if fldr.is_dir() and fldr.stem not in STDLIB_MODULES_TO_KEEP:
            shutil.rmtree(fldr)
            time.sleep(0.1)
    # Remove unwanted modules
    log.info("Clean up extraneous stubs from stdlib")
    for stub in pkg_stdlib_path.glob("*.pyi"):
        if stub.stem not in STDLIB_MODULES_TO_KEEP:
            # print(f"Removing {stub.stem}")
            stub.unlink()

    for name in STDLIB_MODULES_TO_REMOVE:
        if (pkg_stdlib_path / name).exists():
            (pkg_stdlib_path / name).unlink()


def _restore_builtin_parameters(target: Path, typeshed_builtins: cst.Module) -> None:
    """Restore typed parameters lost during docstub enrichment without discarding docstrings."""
    names = {"hasattr", "isinstance"}
    parameters = {
        node.name.value: node.params for node in typeshed_builtins.body if isinstance(node, cst.FunctionDef) and node.name.value in names
    }
    if parameters.keys() != names:
        raise RuntimeError("Expected hasattr and isinstance in the typeshed builtins")

    module = cst.parse_module(target.read_text(encoding="utf-8"))
    body = [
        node.with_changes(params=parameters[node.name.value])
        if isinstance(node, cst.FunctionDef) and node.name.value in parameters
        else node
        for node in module.body
    ]
    target.write_text(module.with_changes(body=body).code, encoding="utf-8")


def merge_docstubs_into_stdlib(
    *,
    dist_stdlib_path: Path,
    docstubs_path: Path,
    boardstub_path: Path,
    dry_run=False,
):
    """
    Merge docstubs into the stdlib.

    Args:
        dist_stdlib_path (Path): The path to the destination stdlib folder.
        docstubs_path (Path): The path to the docstubs folder.
        dry_run (bool, optional): Whether to perform a dry run or not.
    """
    write_back = not dry_run
    show_diff = dry_run

    boosts = [
        Boost(
            "collections",
            all=["OrderedDict", "defaultdict", "deque", "namedtuple"],
        ),
        Boost("os"),
        Boost("sys"),
        Boost("ssl"),
        Boost("io"),
        Boost("array"),
        # evaluating
        # Boost("tls"), # -- MicroPython only - does not exists in stdlib
        Boost("socket"),  # not available in all boards ...
        Boost("json"),
        Boost("struct"),
        Boost("builtins"),
    ]

    for boost in boosts:
        source_path = docstubs_path / boost.source
        target_path = dist_stdlib_path / boost.target
        if not source_path.exists():
            log.warning(f"Docstub {source_path} does not exist")
            continue
        if not target_path.exists():
            if target_path.with_suffix(".pyi").exists():
                target_path = target_path.with_suffix(".pyi")
            else:
                continue
        log.info(f"Enriching {target_path}")
        original_builtins = (
            cst.parse_module(target_path.read_text(encoding="utf-8")) if boost.stub_name == "builtins" and write_back else None
        )
        result = enrich_folder(
            source_path,  # source
            target_path,  # desr
            show_diff=show_diff,
            write_back=write_back,
            ext=".pyi",
            copy_params=True,
            copy_docstr=True,
        )
        if original_builtins is not None:
            _restore_builtin_parameters(target_path, original_builtins)
        if boost.all:
            update_public_interface(boost, target_path)
        if boost.source:
            # read the toplevel vars from the docstub and firmware stubs
            keep = find_toplevel_vars(docstubs_path / boost.source)
            keep.update(find_toplevel_vars(boardstub_path / boost.source))
            if "io" in boost.stub_name:
                keep.add("open")  # open is not in the io docstub
            update_module_vars(target_path, keep)

        if result:
            log.info(f"Enriched {target_path}")


def update_public_interface(boost: Boost, module_path: Path):
    """
    Update the public interface (__all__) of a module.
    Uses very basic parsing - just replace the __all__ line with the new one.

    Args:
        boost (Boost): The Boost object containing the module information.
        module_path (Path): The path to the module file.
    """
    # TODO: fragile, replace by libcst codemod
    if module_path.is_dir():
        module_path = module_path / "__init__.pyi"
    try:
        with open(module_path, "r") as f:
            lines = f.readlines()
        found_all = False
        for i, line in enumerate(lines):
            if line.startswith("__all__ = "):
                lines[i] = f"__all__ = {repr(boost.all)}\n"
                found_all = True
        if not found_all:
            lines.append(f"__all__ = {repr(boost.all)}\n")
        with open(module_path, "w") as f:
            f.writelines(lines)
    except Exception as e:
        log.error(f"Failed to update __all__ in {module_path}: {e}")


def update_mpy_shed(reference_path: Path, dist_stdlib_path: Path):
    """
    Update the _mpy_shed from the reference stubs.
    """
    log.info("Update _mpy_shed from the reference stubs")
    shutil.rmtree(dist_stdlib_path / "_mpy_shed", ignore_errors=True)
    shutil.copytree(
        reference_path / "_mpy_shed",
        dist_stdlib_path / "_mpy_shed",
        dirs_exist_ok=True,
    )


def update_asyncio_manual(reference_path: Path, dist_stdlib_path: Path):
    """
    Update the asyncio stubs from the manual updated copy.
    """
    log.info("Update asyncio stubs from reference/handcrafted copy")
    src_asyncio = reference_path / "stdlib/asyncio"
    dst_asyncio = dist_stdlib_path / "stdlib/asyncio"
    assert src_asyncio.exists(), f"src_asyncio {src_asyncio} does not exist"
    # copy the asyncio module
    shutil.rmtree(dst_asyncio, ignore_errors=True)
    shutil.copytree(src_asyncio, dst_asyncio, dirs_exist_ok=True)
    # copy _asyncio.pyi
    shutil.copyfile(reference_path / "stdlib" / "_asyncio.pyi", dist_stdlib_path / "stdlib" / "_asyncio.pyi")


def record_stdlib_releases(rootpath: Path, releases: list[tuple[str, bool]]) -> int:
    """Record published package versions without overwriting existing history."""
    data_path = rootpath / "data"
    if not (data_path / "all_packages.db").is_file():
        raise FileNotFoundError(f"Package database not found: {data_path / 'all_packages.db'}")
    parsed = [(Version(version), yanked) for version, yanked in releases]
    conn = get_database(data_path, production=True)
    inserted = 0
    try:
        with conn:
            for version, yanked in parsed:
                mpy_version = version.base_version
                if version.is_prerelease or version.is_devrelease:
                    mpy_version += "-preview"
                cursor = conn.execute(
                    """
                    INSERT INTO packages (name, description, mpy_version, pkg_version, publish, port, board, variant, package_type)
                    SELECT ?, ?, ?, ?, ?, '', '', '', 'hatch'
                    WHERE NOT EXISTS (SELECT 1 FROM packages WHERE name = ? AND pkg_version = ?)
                    """,
                    (
                        STDLIB_PACKAGE_NAME,
                        "MicroPython stdlib stubs",
                        mpy_version,
                        str(version),
                        not yanked,
                        STDLIB_PACKAGE_NAME,
                        str(version),
                    ),
                )
                inserted += cursor.rowcount
    finally:
        conn.close()
    return inserted


def sync_stdlib_history(rootpath: Path) -> int:
    """Import PyPI releases from 1.23.0, retaining yanked history without exporting it."""
    with urllib.request.urlopen(STDLIB_PYPI_URL, timeout=30) as response:
        releases = json.load(response)["releases"]
    history = [
        (version, all(file["yanked"] for file in files))
        for version, files in releases.items()
        if files and Version(version) >= Version("1.23.0")
    ]
    return record_stdlib_releases(rootpath, history)


def publish_stdlib(rootpath: Path, dist_stdlib_path: Path) -> None:
    """Upload the stdlib distribution and record its version after a successful upload."""
    import keyring

    with (dist_stdlib_path / "pyproject.toml").open("rb") as project_file:
        project = tomllib.load(project_file)["project"]
    if project["name"] != STDLIB_PACKAGE_NAME:
        raise ValueError(f"Unexpected package name: {project['name']}")
    package_version = str(Version(project["version"]))
    if not (rootpath / "data" / "all_packages.db").is_file():
        raise FileNotFoundError(f"Package database not found: {rootpath / 'data' / 'all_packages.db'}")
    publish_cmd = ["uv", "publish", "-u", "__token__", "-p", keyring.get_password("stubber", "uv_pipy_token")]
    result = subprocess.run(publish_cmd, cwd=dist_stdlib_path, text=True, capture_output=True)
    if result.returncode != 0:
        raise click.ClickException((result.stderr or result.stdout or "Publish failed").strip())
    record_stdlib_releases(rootpath, [(package_version, False)])


@click.command()
# Boolean flags: use dual-form (--flag/--no-flag) so users can explicitly enable/disable
@click.option("--clone/--no-clone", help="Clone the typeshed repo.", default=True, show_default=True)
@click.option(
    "--version",
    "-v",
    type=str,
    help="Specify Micropython version",
    default=get_stable_mp_version(),
    show_default=True,
)
@click.option(
    "--typeshed/--no-typeshed",
    "-t",
    help="Update stdlib from the typeshed repo.",
    default=True,
    show_default=True,
)
@click.option(
    "--merge/--no-merge",
    "-m",
    help="Merge the docstubs into the stdlib.",
    default=True,
    show_default=True,
)
@click.option("--publish/--no-publish", help="Publish the stdlib-stubs module.", default=False, show_default=True)
@click.option("--build/--no-build", "-b", help="Build the stdlib-stubs module.", default=True, show_default=True)
@click.option("--clean/--no-clean", "-c", help="Clean the build directories.", default=True, show_default=True)
@click.option("--sync-history", is_flag=True, help="Import published stdlib package history from PyPI into the package database.")
def update(
    version: Optional[str] = None,
    clone: bool = False,
    typeshed: bool = True,
    merge: bool = True,
    build: bool = True,
    publish: bool = False,
    clean: bool = True,
    sync_history: bool = False,
):
    """
    Update the micropython-stdlib-stubs package and create a wheel file.
    """
    if sync_history:
        count = sync_stdlib_history(Path(__file__).resolve().parents[2])
        log.info(f"Imported {count} stdlib release records")
        return

    # Read from CONFIG, from a parent's pyproject.toml
    CONFIG = readconfig(Path(__file__).parent.parent)

    log.info(CONFIG.config_path)
    # print(repr(CONFIG))
    if not version:
        version = get_stable_mp_version()

    flat_version = clean_version(version, flat=True, drop_v=False)
    log.info(f"Build micropython-stdlib-stubs for version: {version}")

    rootpath = CONFIG.config_path
    # if not rootpath.is_absolute() and CONFIG.config_path:
    #     rootpath = CONFIG.config_path / rootpath

    log.info(f"Using rootpath: {rootpath}")

    dist_stdlib_path = rootpath / "publish/micropython-stdlib-stubs"
    docstubs_path = rootpath / f"stubs/micropython-{flat_version}-docstubs"
    typeshed_path = rootpath / "repos/typeshed"
    reference_path = rootpath / "reference"

    # check that the paths exist
    assert rootpath.exists(), f"rootpath {rootpath} does not exist"
    assert dist_stdlib_path.exists(), f"dist_stdlib_path {dist_stdlib_path} does not exist"
    assert docstubs_path.exists(), f"docstubs_path {docstubs_path} does not exist"
    # find any firmware board stub folder for this version instead of hardcoding a board name
    boardstub_path = find_boardstub_path(rootpath / "stubs", flat_version)
    if not boardstub_path or not boardstub_path.exists():
        raise FileNotFoundError(
            f"No firmware board stub folder found for version {flat_version} in {rootpath / 'stubs'}.\n"
            "Please first run 'stubber mcu' on at least one board for this version to match the 'io' module globals"
        )

    if clone:
        # clone typeshed if needed and switch to the pinned commit hash
        clone_typeshed(typeshed_path, read_expected_typeshed_commit(dist_stdlib_path))

    assert typeshed_path.exists(), f"typeshed_path {typeshed_path} does not exist"

    if clean:
        # remove and recreate these folders
        for folder in (dist_stdlib_path / "stdlib", dist_stdlib_path / "_mpy_shed"):
            shutil.rmtree(folder, ignore_errors=True)
            folder.mkdir(parents=True, exist_ok=True)

    if typeshed:
        # check if the typeshed repo is at the correct commit hash, if not then check it out
        ensure_typeshed_commit(typeshed_path, read_expected_typeshed_commit(dist_stdlib_path))
        update_stdlib_from_typeshed(dist_stdlib_path, typeshed_path)

    ## always update the _mpy_shed
    update_mpy_shed(reference_path, dist_stdlib_path)
    ## always update the asyncio stubs
    update_asyncio_manual(reference_path, dist_stdlib_path)

    if merge:
        merge_docstubs_into_stdlib(
            dist_stdlib_path=dist_stdlib_path,
            docstubs_path=docstubs_path,
            boardstub_path=boardstub_path,
        )

    # promote @mp_available() functions trapped inside platform conditionals
    promote_mp_available_from_conditionals(dist_stdlib_path / "stdlib")

    # tidy up the stubs
    do_post_processing([dist_stdlib_path / "stdlib"], stubgen=False, format=True, autoflake=True)

    # remove typerchecker noise from typeshed ,
    # so that the actual issues caused by micropython stubs are more visible
    add_type_ignore(dist_stdlib_path / "stdlib")

    # comment out some lines that cause issues
    comment_out_lines(dist_stdlib_path / "stdlib")

    # hide cpython APIs by renaming defs in the stdlib stubs
    change_lines(dist_stdlib_path / "stdlib")

    # Apply MicroPython-specific runtime compatibility patches that are not
    # represented by upstream typeshed or docstub merges.
    apply_micropython_patches(reference_path, dist_stdlib_path, version)

    # update the last changed date-time so uv can detect the update
    Path(dist_stdlib_path / "pyproject.toml").touch()

    # do some patches to typing.pyi
    update_typing_pyi(rootpath, dist_stdlib_path)

    # format the generated stubs with ruff
    log.info("Format the stdlib-stubs with ruff")
    subprocess.check_call(["ruff", "format", str(dist_stdlib_path)])

    if build or publish:
        try:
            subprocess.check_call(
                # ["uv", "build", "--wheel"],
                ["uv", "build", "--index-strategy", "unsafe-best-match", "--wheel"],
                cwd=dist_stdlib_path,
            )
        except subprocess.CalledProcessError as e:
            # Show a concise error without a Python traceback, preferring captured output
            msg = _extract_error_lines(getattr(e, "stderr", "") or getattr(e, "output", "") or str(e))
            if msg:
                raise click.ClickException(msg) from None
            raise click.ClickException(f"Build failed with exit code {e.returncode}.") from None

        if publish:
            print(f"Publishing stdlib-stubs module... {version}")
            publish_stdlib(rootpath, dist_stdlib_path)


if __name__ == "__main__":
    update()
