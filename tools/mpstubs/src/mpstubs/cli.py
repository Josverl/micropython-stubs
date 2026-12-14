from __future__ import annotations

import argparse
import fnmatch
import json
import os
import queue
import re
import shlex
import shutil
import signal
import stat
import subprocess
import sys
import threading
import time
from contextvars import ContextVar
from dataclasses import dataclass
from importlib.resources import files
from pathlib import Path
from typing import Callable, TextIO

from . import __version__

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

DEFAULT_STABLE_VERSION = "v1.28.0.*"
KNOWN_TYPE_CHECKERS = {"pyright", "mypy", "ty", "pyrefly", "zuban", "ruff"}
TYPE_CHECKER_NONE = "none"
DEFAULT_SOURCE_LOCATION = "src"


STYLE_BOLD = "bold green"
STYLE_NORMAL = "cyan"
STYLE_WARNING = "bold darkorange"

_output: ContextVar[Callable[[str], None] | None] = ContextVar("mpstubs_output", default=None)


def qprint(message: object, *, style: str = "", file: TextIO | None = None, end: str = "\n") -> None:
    output = _output.get()
    if output is None:
        print(message, file=file, end=end)
    else:
        output(f"{message}{end}")


def _ty_typeshed_dir_name(stub_path: str) -> str:
    return f"{stub_path}-stdlib"


def _ty_typeshed_config_path(stub_path: str) -> str:
    return f"./{_ty_typeshed_dir_name(stub_path)}"


@dataclass(frozen=True)
class StubPackage:
    package: str
    version: str
    port: str
    board: str


def _normalize_version(version: str) -> str:
    return version.strip().lower().lstrip("v")


def _stub_version_specifier(version: str) -> str:
    normalized = _normalize_version(version)
    parts = normalized.split(".")
    if all(part.isdigit() for part in parts):
        return f"=={normalized}.*"
    return f"=={normalized}"


def _stub_requirement(package: StubPackage) -> str:
    return f"{package.package}{_stub_version_specifier(package.version)}"


def read_project_stub_requirement(project_dir: str | Path) -> tuple[str, str | None] | None:
    config_path = Path(project_dir) / "pyproject.toml"
    if not config_path.exists():
        return None

    try:
        with config_path.open("rb") as config:
            data = tomllib.load(config)
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise ValueError(f"Could not read stub defaults from {config_path}: {exc}") from exc

    project = data.get("project", {})
    extras = project.get("optional-dependencies", {}) if isinstance(project, dict) else None
    requirements = extras.get("stubs", []) if isinstance(extras, dict) else None
    if not isinstance(requirements, list) or not all(isinstance(item, str) for item in requirements):
        raise ValueError(f"Expected a list of strings in [project.optional-dependencies].stubs in {config_path}")

    selections: list[tuple[str, str | None]] = []
    for requirement in requirements:
        match = re.fullmatch(r"(micropython-[a-z0-9_.-]+-stubs)(?:\s*==\s*([^\s,;]+))?", requirement.strip(), re.IGNORECASE)
        if match:
            selections.append((match[1], match[2]))
        elif requirement.strip().lower().startswith("micropython-"):
            qprint(
                f"Warning: cannot use '{requirement}' as a stub default from {config_path}; "
                "expected a package name with an optional ==version. Select a package explicitly.",
                style=STYLE_WARNING,
                file=sys.stderr,
            )
            return None

    if len(selections) > 1:
        qprint(
            f"Warning: multiple MicroPython stub requirements in {config_path}; select a package explicitly.",
            style=STYLE_WARNING,
            file=sys.stderr,
        )
        return None
    return selections[0] if selections else None


def read_project_type_checkers(project_dir: str | Path, available: list[str]) -> set[str]:
    config_path = Path(project_dir) / "pyproject.toml"
    if not config_path.exists():
        return set()
    try:
        with config_path.open("rb") as config:
            data = tomllib.load(config)
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise ValueError(f"Could not read checker defaults from {config_path}: {exc}") from exc

    tools = data.get("tool", {})
    if not isinstance(tools, dict):
        raise ValueError(f"Expected a table in [tool] in {config_path}")
    return {name for name in available if isinstance(tools.get(name), dict)}


def _version_key(version: str) -> tuple[int, int, int, int]:
    value = _normalize_version(version)
    preview = 1 if "preview" in value else 0
    nums = value.split("-")[0].split(".")
    try:
        padded = [int(part) for part in nums] + [0, 0, 0]
    except ValueError as exc:
        raise ValueError(f"Unsupported version value in package metadata: {version}") from exc
    major, minor, patch = padded[:3]
    return (major, minor, patch, -preview)


def _load_stub_packages() -> list[StubPackage]:
    resource = files("mpstubs").joinpath("data").joinpath("stub-packages.json")
    package_dir = Path(__file__).resolve().parent
    project_dir = package_dir.parent.parent
    if not resource.is_file() and package_dir.parent.name == "src" and (project_dir / "pyproject.toml").is_file():
        resource = project_dir.parent.parent / "data" / "stub-packages.json"
    payload = json.loads(resource.read_text(encoding="utf-8"))
    return [StubPackage(*row[:4]) for row in payload.get("packages", []) if len(row) >= 4]


def _load_pyproject_template() -> str:
    return files("mpstubs").joinpath("data").joinpath("pyproject.toml").read_text(encoding="utf-8")


def package_sort_key(package_name: str) -> tuple[str, str]:
    normalized = package_name.removesuffix("-stubs")
    return (normalized, package_name)


def select_stub_package(
    packages: list[StubPackage],
    package_name: str,
    version: str,
) -> StubPackage:
    lookup = package_name.lower()
    candidates = [pkg for pkg in packages if pkg.package.lower() == lookup]

    if not candidates:
        raise ValueError(f"No matching stub package found for package '{package_name}'.")

    matching = filter_packages_by_version(candidates, version=version)
    if not matching:
        versions = sorted({_normalize_version(pkg.version) for pkg in candidates})
        raise ValueError(f"Version '{version}' not found. Available versions: {', '.join(versions)}")
    return max(matching, key=lambda pkg: _version_key(pkg.version))


def filter_packages_by_version(candidates: list[StubPackage], version: str) -> list[StubPackage]:
    req_version = _normalize_version(version)
    if req_version == "latest":
        filtered = [pkg for pkg in candidates if "preview" not in pkg.version.lower()]
        return filtered or candidates

    if "*" in req_version:
        if req_version.endswith(".*"):
            base = req_version[:-2]
            filtered = []
            for pkg in candidates:
                normalized = _normalize_version(pkg.version)
                if normalized == base or normalized.startswith(f"{base}."):
                    filtered.append(pkg)
            return filtered
        return [pkg for pkg in candidates if fnmatch.fnmatch(_normalize_version(pkg.version), req_version)]

    return [pkg for pkg in candidates if _normalize_version(pkg.version) == req_version]


def extract_tool_sections(template: str) -> dict[str, str]:
    pattern = re.compile(r"(?ms)^\[tool\.(?P<name>[^\]]+)\]\n(?P<body>.*?)(?=^\[tool\.|\Z)")
    sections: dict[str, str] = {}
    for match in pattern.finditer(template):
        name = match.group("name").strip().lower()
        body_lines = match.group("body").splitlines()
        # Drop trailing separator comments/blank lines that belong to the next block.
        while body_lines and (not body_lines[-1].strip() or body_lines[-1].lstrip().startswith("#")):
            body_lines.pop()
        body = "\n".join(body_lines)
        sections[name] = f"[tool.{name}]\n{body}\n"
    return sections


def available_type_checkers(sections: dict[str, str]) -> list[str]:
    checker_names = {name.split(".", 1)[0] for name in sections}
    available = [name for name in sorted(checker_names) if name in KNOWN_TYPE_CHECKERS]
    return available or sorted(sections)


def ordered_type_checker_choices(checkers: list[str]) -> list[str]:
    ordered: list[str] = []
    if "pyright" in checkers:
        ordered.append("pyright")
    ordered.extend(name for name in checkers if name not in {"pyright", TYPE_CHECKER_NONE})
    return ordered


def sections_for_type_checker(sections: dict[str, str], type_checker: str) -> list[tuple[str, str]]:
    selected: list[tuple[str, str]] = []
    for name in sorted(sections):
        if name == type_checker or name.startswith(f"{type_checker}."):
            selected.append((f"tool.{name}", sections[name]))
    return selected


def normalize_type_checker_selection(value: str | None) -> str | None:
    normalized = (value or "").strip().lower()
    if not normalized or normalized == TYPE_CHECKER_NONE:
        return None
    return normalized


def source_location_choices(project_dir: str | Path) -> list[str]:
    project_root = Path(project_dir).resolve()
    choices = [DEFAULT_SOURCE_LOCATION, "."]
    if project_root.exists() and project_root.is_dir():
        for child in sorted(project_root.iterdir()):
            if child.is_dir() and not child.name.startswith((".", "_", "typings")):
                choices.append(child.name)

    ordered: list[str] = []
    for choice in choices:
        if choice not in ordered:
            ordered.append(choice)
    return ordered


def scaffold_default(project_dir: str | Path) -> bool:
    """Treat a missing or empty project directory as a new project."""
    project_root = Path(project_dir).expanduser()
    try:
        info = project_root.stat()
    except FileNotFoundError:
        return True
    if not stat.S_ISDIR(info.st_mode):
        raise ValueError(f"Project path is not a directory: {project_root}")
    with os.scandir(project_root) as entries:
        return next(entries, None) is None


def _setup_summary(project_dir: str | Path, package_name: str) -> str:
    return f"Successfully configured {Path(project_dir).expanduser().resolve()} for {package_name}."


def create_scaffold(project_root: Path, source_location: str, cancel_event: threading.Event | None = None) -> None:
    source = project_root / source_location
    _check_cancel(cancel_event)
    (source / "lib").mkdir(parents=True, exist_ok=True)
    if sys.platform == "win32":
        script_name = "runme.ps1"
        script_source = source_location.replace("'", "''")
    else:
        script_name = "runme.sh"
        script_source = shlex.quote(source_location)
    templates = files("mpstubs").joinpath("scaffold")
    targets = (
        (source / "main.py", "main.py", source_location, False),
        (project_root / script_name, script_name, script_source, sys.platform != "win32"),
    )
    for path, template, replacement, executable in targets:
        _check_cancel(cancel_event)
        content = templates.joinpath(template).read_text(encoding="utf-8").replace("{{src_folder}}", replacement)
        if path.is_dir():
            raise ValueError(f"Cannot create scaffold file; path is a directory: {path}")
        try:
            with path.open("x", encoding="utf-8", newline="\n") as output:
                output.write(content)
        except FileExistsError:
            qprint(f"Preserved existing {path}", style=STYLE_NORMAL)
        except PermissionError:
            if path.is_dir():
                raise ValueError(f"Cannot create scaffold file; path is a directory: {path}")
            raise
        else:
            if executable and os.name != "nt":
                path.chmod(path.stat().st_mode | 0o111)
            qprint(f"Created {path}", style=STYLE_NORMAL)


def prompt_for_gitignore_update(project_dir: Path, pattern: str) -> bool:
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        qprint(
            f"Warning: non-interactive session; skipping .gitignore update for {pattern}. "
            "Use --update-gitignore=always to apply automatically.",
            style=STYLE_WARNING,
            file=sys.stderr,
        )
        return False

    from .ui import confirm_gitignore

    return confirm_gitignore(project_dir, pattern)


def render_pyproject(template: str, stub_path: str, source_location: str = DEFAULT_SOURCE_LOCATION) -> str:
    source_path = (source_location or DEFAULT_SOURCE_LOCATION).strip() or DEFAULT_SOURCE_LOCATION
    source_lib_path = f"{source_path}/lib" if source_path != "." else "./lib"
    source_files_glob = f"{source_path}/*.py"

    rendered = template
    rendered = rendered.replace('include = ["src"]', f'include = ["{source_path}"]')
    rendered = rendered.replace('extraPaths = ["src/lib"]', f'extraPaths = ["{source_lib_path}"]')
    rendered = rendered.replace('files = "src/*.py"', f'files = "{source_files_glob}"')
    rendered = rendered.replace('files = ["src/*.py"]', f'files = ["{source_files_glob}"]')
    rendered = rendered.replace('mypy_path = "src/lib,typings"', f'mypy_path = "{source_lib_path},{stub_path}"')
    rendered = rendered.replace(
        'mypy_path = ["src/lib", "typings", "typings/stdlib"]',
        f'mypy_path = ["{source_lib_path}", "{stub_path}", "{stub_path}/stdlib"]',
    )
    rendered = rendered.replace('project-includes = ["src/**/*.py"]', f'project-includes = ["{source_path}/**/*.py"]')
    rendered = rendered.replace('search-path = ["src/lib", "typings"]', f'search-path = ["{source_lib_path}", "{stub_path}"]')
    rendered = rendered.replace('typeshed-path = "typings"', f'typeshed-path = "{stub_path}"')
    rendered = rendered.replace('"**/typings"', f'"**/{stub_path}"')
    rendered = rendered.replace('"**/typings/**"', f'"**/{stub_path}/**"')
    rendered = rendered.replace('"typings/**"', f'"{stub_path}/**"')
    rendered = rendered.replace('stubPath = "typings"', f'stubPath = "{stub_path}"')
    rendered = rendered.replace('typeshedPath = "typings"', f'typeshedPath = "{stub_path}"')
    rendered = rendered.replace('mypy_path = "typings"', f'mypy_path = "{stub_path}"')
    rendered = rendered.replace('custom_typeshed_dir = "typings"', f'custom_typeshed_dir = "{stub_path}"')
    rendered = rendered.replace('extra-paths = ["typings"]', f'extra-paths = ["{stub_path}"]')
    rendered = rendered.replace('extend-exclude = ["typings"]', f'extend-exclude = ["{stub_path}"]')
    rendered = rendered.replace('typeshed = "./typings-stdlib"', f'typeshed = "{_ty_typeshed_config_path(stub_path)}"')
    rendered = rendered.replace(json.dumps(r"typings[\/].*"), json.dumps(f"{stub_path}[\\/].*"))
    rendered = rendered.replace('"typings[\\/].*"', f'"{stub_path}[\\\\/].*"')
    return rendered


def _upsert_toml_section(existing_text: str, section_header: str, section_text: str) -> str:
    pattern = re.compile(rf"(?ms)^\[{re.escape(section_header)}\]\n.*?(?=^\[|\Z)")
    replacement = section_text.rstrip() + "\n"
    if pattern.search(existing_text):
        return pattern.sub(replacement, existing_text, count=1)

    if not existing_text.strip():
        return replacement

    return existing_text.rstrip() + "\n\n" + replacement


def _get_toml_section(existing_text: str, section_header: str) -> str | None:
    pattern = re.compile(rf"(?ms)^\[{re.escape(section_header)}\]\n.*?(?=^\[|\Z)")
    match = pattern.search(existing_text)
    if not match:
        return None
    return match.group(0).rstrip() + "\n"


def _toml_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


def _initial_project_section(project_dir: Path) -> str:
    project_name = _toml_escape(project_dir.resolve().name)
    return f'[project]\nname = "{project_name}"\nversion = "0.1.0"\ndescription = "A MicroPython project"\n'


def _render_optional_dependencies_body(existing_body: str, requirement: str, target: str) -> str:
    lines = existing_body.splitlines()
    cleaned: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if re.match(r"^stubs\s*=", stripped):
            if "[" in stripped and "]" not in stripped:
                i += 1
                while i < len(lines) and "]" not in lines[i]:
                    i += 1
                if i < len(lines):
                    i += 1
            else:
                i += 1
            while cleaned and not cleaned[-1].strip():
                cleaned.pop()
            if cleaned and cleaned[-1].strip().startswith("# uv pip install -r pyproject.toml --extra stubs --target"):
                cleaned.pop()
            if cleaned and cleaned[-1].strip().startswith("# install to folder"):
                cleaned.pop()
            continue

        cleaned.append(line)
        i += 1

    while cleaned and not cleaned[-1].strip():
        cleaned.pop()

    if cleaned:
        cleaned.append("")
    cleaned.append(f"# install to folder {target}")
    cleaned.append(f"# uv pip install -r pyproject.toml --extra stubs --target {target}")
    cleaned.append("stubs = [")
    cleaned.append(f'  "{requirement}"')
    cleaned.append("]")
    return "\n".join(cleaned)


def write_optional_dependencies(pyproject_path: Path, package: StubPackage, target: str) -> None:
    pyproject_path.parent.mkdir(parents=True, exist_ok=True)
    requirement = _stub_requirement(package)
    section_header = "project.optional-dependencies"
    existing_text = pyproject_path.read_text(encoding="utf-8") if pyproject_path.exists() else ""

    if not existing_text.strip():
        existing_text = _initial_project_section(pyproject_path.parent)

    current = _get_toml_section(existing_text, section_header=section_header)

    if current is None:
        body = _render_optional_dependencies_body("", requirement=requirement, target=target)
    else:
        body = _render_optional_dependencies_body(
            current.split("\n", 1)[1],
            requirement=requirement,
            target=target,
        )

    section_text = f"[{section_header}]\n{body}\n"
    merged = _upsert_toml_section(existing_text, section_header=section_header, section_text=section_text)
    pyproject_path.write_text(merged, encoding="utf-8")
    qprint(f"Updated [{section_header}] stubs dependency: {requirement}", style=STYLE_NORMAL)


def ensure_gitignore_typings_with_mode(project_dir: Path, mode: str) -> None:
    gitignore = project_dir / ".gitignore"
    line = "typings*"
    if mode not in {"ask", "always", "never"}:
        raise ValueError(f"Unsupported gitignore mode: {mode}")

    if not gitignore.exists():
        if mode == "never":
            qprint(f"Skipping .gitignore update: {line} is recommended.", style=STYLE_WARNING)
            return
        if mode == "ask" and not prompt_for_gitignore_update(project_dir, line):
            qprint(f"Skipped .gitignore update for {line}", style=STYLE_WARNING)
            return
        gitignore.write_text(f"{line}\n", encoding="utf-8")
        qprint(f"Created .gitignore with {line}", style=STYLE_NORMAL)
        return

    lines = gitignore.read_text(encoding="utf-8").splitlines()
    active_patterns = {ln.strip() for ln in lines if ln.strip() and not ln.strip().startswith("#")}
    if line in active_patterns or "typings" in active_patterns or "**/typings*" in active_patterns:
        return

    if mode == "never":
        qprint(f"Skipping .gitignore update: {line} is recommended.", style=STYLE_WARNING)
        return
    if mode == "ask" and not prompt_for_gitignore_update(project_dir, line):
        qprint(f"Skipped .gitignore update for {line}", style=STYLE_WARNING)
        return

    content = gitignore.read_text(encoding="utf-8")
    suffix = "" if (not content or content.endswith("\n")) else "\n"
    gitignore.write_text(content + suffix + f"{line}\n", encoding="utf-8")
    qprint(f"Added {line} to {gitignore}", style=STYLE_NORMAL)


def update_pyproject(pyproject_path: Path, section_header: str, section_text: str, force: bool = False) -> None:
    pyproject_path.parent.mkdir(parents=True, exist_ok=True)
    recommended = section_text.rstrip() + "\n"
    initial_project = _initial_project_section(pyproject_path.parent)

    if pyproject_path.exists():
        existing = pyproject_path.read_text(encoding="utf-8")
        if not existing.strip():
            existing = initial_project

        existing_section = _get_toml_section(existing, section_header=section_header)
        if existing_section is None:
            merged = _upsert_toml_section(existing, section_header=section_header, section_text=section_text)
            pyproject_path.write_text(merged, encoding="utf-8")
            qprint(f"Added configuration section [{section_header}] in: {pyproject_path}", style=STYLE_NORMAL)
            return

        if existing_section == recommended:
            qprint(f"Keeping existing section [{section_header}] (already matches recommended settings).", style=STYLE_NORMAL)
            return

        if not force:
            qprint(
                f"Warning: existing section [{section_header}] differs from recommended settings; "
                f"keeping existing values. Use --force to overwrite.",
                style=STYLE_WARNING,
            )
            return

        merged = _upsert_toml_section(existing, section_header=section_header, section_text=section_text)
        pyproject_path.write_text(merged, encoding="utf-8")
        qprint(f"Updated configuration section [{section_header}] in: {pyproject_path}", style=STYLE_NORMAL)
        return

    if section_header == "project":
        pyproject_path.write_text(recommended, encoding="utf-8")
    else:
        pyproject_path.write_text(f"{initial_project}\n{recommended}", encoding="utf-8")
    qprint(f"Created configuration with section [{section_header}] in: {pyproject_path}", style=STYLE_NORMAL)


class SetupCancelled(Exception):
    """Setup was cancelled after confirmation; earlier changes may remain."""


def _check_cancel(cancel_event: threading.Event | None) -> None:
    if cancel_event is not None and cancel_event.is_set():
        raise SetupCancelled("Setup cancelled. Changes already made remain.")


def _terminate_installer(process: subprocess.Popen[str]) -> None:
    if os.name != "posix" and process.poll() is not None:
        return
    try:
        if os.name == "posix":
            os.killpg(process.pid, signal.SIGTERM)
        else:
            process.terminate()
    except ProcessLookupError:
        pass
    try:
        process.wait(timeout=3)
    except subprocess.TimeoutExpired:
        try:
            if os.name == "posix":
                os.killpg(process.pid, signal.SIGKILL)
            else:
                process.kill()
        except ProcessLookupError:
            pass
        process.wait()


def _run_installer_streaming(cmd: list[str], cancel_event: threading.Event) -> subprocess.CompletedProcess[str]:
    _check_cancel(cancel_event)
    process = subprocess.Popen(
        cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=1, start_new_session=os.name == "posix"
    )
    assert process.stdout is not None and process.stderr is not None
    messages: queue.Queue[tuple[str, str | Exception | None]] = queue.Queue()

    def read_stream(name: str, stream: TextIO) -> None:
        try:
            for line in stream:
                messages.put((name, line))
        except (OSError, UnicodeError) as exc:
            messages.put((name, exc))
        finally:
            stream.close()
            messages.put((name, None))

    for name, stream in (("stdout", process.stdout), ("stderr", process.stderr)):
        threading.Thread(target=read_stream, args=(name, stream), daemon=True).start()

    output: dict[str, list[str]] = {"stdout": [], "stderr": []}
    open_streams = 2
    finished = False
    try:
        while open_streams:
            if cancel_event.is_set():
                raise SetupCancelled("Setup cancelled. Changes already made remain.")
            try:
                name, line = messages.get(timeout=0.1)
            except queue.Empty:
                continue
            if line is None:
                open_streams -= 1
            elif isinstance(line, Exception):
                raise RuntimeError(f"Could not read installer {name}: {line}") from line
            else:
                output[name].append(line)
                qprint(line, end="", file=sys.stderr if name == "stderr" else None)
        returncode = process.wait()
        _check_cancel(cancel_event)
        finished = True
        return subprocess.CompletedProcess(cmd, returncode, "".join(output["stdout"]), "".join(output["stderr"]))
    finally:
        if not finished:
            _terminate_installer(process)


def install_stubs(package: StubPackage, target: Path, *, cancel_event: threading.Event | None = None) -> None:
    version_specifier = _stub_version_specifier(package.version)

    _check_cancel(cancel_event)
    target.mkdir(parents=True, exist_ok=True)
    requirement = f"{package.package}{version_specifier}"

    if shutil.which("uv"):
        cmd = [
            "uv",
            "pip",
            "install",
            "-U",
            requirement,
            "--target",
            str(target),
        ]
    elif shutil.which("pipx"):
        cmd = [
            "pipx",
            "run",
            "--spec",
            "pip",
            "pip",
            "install",
            "-U",
            requirement,
            "--target",
            str(target),
        ]
    elif shutil.which("pip"):
        cmd = [
            "pip",
            "install",
            "-U",
            "--no-user",
            requirement,
            "--target",
            str(target),
        ]
    else:
        raise RuntimeError(
            "Could not install stubs: none of 'uv', 'pipx', or 'pip' is available. Install uv, or install pipx/pip and retry."
        )

    qprint(f"Install command: {' '.join(cmd)}", style=STYLE_NORMAL)
    if cancel_event is None:
        result = subprocess.run(cmd, check=False, capture_output=True, text=True)
        if result.stdout:
            qprint(result.stdout, end="", style=STYLE_NORMAL)
        if result.stderr:
            stderr_style = STYLE_NORMAL if result.returncode == 0 else STYLE_WARNING
            qprint(result.stderr, end="", file=sys.stderr, style=stderr_style)
    else:
        result = _run_installer_streaming(cmd, cancel_event)

    if result.returncode == 0:
        return

    metadata_error = "Failed to read metadata from installed package" in (result.stderr or "")
    if metadata_error:
        _check_cancel(cancel_event)
        qprint(
            f"Warning: install target appears corrupted ({target}); cleaning and retrying once.",
            style=STYLE_WARNING,
            file=sys.stderr,
        )
        if target.exists():
            shutil.rmtree(target)
        target.mkdir(parents=True, exist_ok=True)
        if cancel_event is None:
            subprocess.run(cmd, check=True)
        else:
            retry = _run_installer_streaming(cmd, cancel_event)
            retry.check_returncode()
        return

    raise subprocess.CalledProcessError(result.returncode, cmd, output=result.stdout, stderr=result.stderr)


def _copy_tree_contents(src: Path, dst: Path) -> int:
    copied = 0
    if not src.exists() or not src.is_dir():
        return copied

    for p in sorted(src.rglob("*")):
        rel = p.relative_to(src)
        target = dst / rel
        if p.is_dir():
            target.mkdir(parents=True, exist_ok=True)
            continue

        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, target)
        copied += 1

    return copied


def build_ty_stdlib_typeshed(typings_dir: Path, output_dir: Path, clean: bool = True) -> None:
    if not typings_dir.exists() or not typings_dir.is_dir():
        raise ValueError(f"Typings folder does not exist or is not a directory: {typings_dir}")

    merged_stdlib = output_dir / "stdlib"
    if clean and output_dir.exists():
        shutil.rmtree(output_dir)

    merged_stdlib.mkdir(parents=True, exist_ok=True)

    _copy_tree_contents(typings_dir / "stdlib", merged_stdlib)
    for p in sorted(typings_dir.glob("*.pyi")):
        shutil.copy2(p, merged_stdlib / p.name)

    qprint(f"Created Ty stdlib typeshed at: {merged_stdlib}", style=STYLE_NORMAL)


def cli_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="mpstubs", description="Set up MicroPython stubs in a local project.")
    parser.add_argument(
        "--package",
        help="Exact package name (for example: micropython-rp2-rpi_pico_w-stubs). Defaults to the project's stubs extra.",
    )
    parser.add_argument(
        "--version",
        help=(
            "Version number or wildcard (for example: 1.28.0, v1.28.0, v1.28.0.*) or 'stable'. "
            f"Defaults to the project's stubs extra, otherwise {DEFAULT_STABLE_VERSION}."
        ),
    )
    parser.add_argument("--target", default="typings", help="Destination folder for installed stubs.")
    parser.add_argument("project_dir", nargs="?", default=".", help="Project folder where pyproject.toml is created (default: .).")
    parser.add_argument(
        "--type-checker",
        help="Static type checker section to merge from template (for example: pyright, mypy) or 'none' to skip pyproject changes.",
    )
    parser.add_argument(
        "--force", action="store_true", help="Overwrite existing checker sections when they differ from recommended settings."
    )
    parser.add_argument(
        "--update-gitignore",
        choices=["ask", "always", "never"],
        default="ask",
        help="Whether to add typings* to .gitignore when missing (default: ask).",
    )
    scaffold = parser.add_mutually_exclusive_group()
    scaffold.add_argument("--scaffold", dest="scaffold", action="store_true", help="Add missing basic project scaffold files.")
    scaffold.add_argument("--no-scaffold", dest="scaffold", action="store_false", help="Do not add basic project scaffold files.")
    parser.set_defaults(scaffold=None)
    return parser


def apply_setup(
    *,
    packages: list[StubPackage],
    package_name: str,
    version: str,
    project_dir: str,
    source_location: str,
    target_name: str,
    type_checkers: list[str],
    gitignore_mode: str,
    force: bool,
    scaffold: bool = False,
    cancel_event: threading.Event | None = None,
) -> None:
    _check_cancel(cancel_event)
    selected = select_stub_package(packages, package_name=package_name, version=version)
    selected_sections: list[tuple[str, str]] = []
    if type_checkers:
        try:
            template = _load_pyproject_template()
        except (OSError, ValueError) as exc:
            raise ValueError(f"Could not load bundled pyproject template: {exc}") from exc
        sections = extract_tool_sections(render_pyproject(template, target_name, source_location=source_location))
        checkers = available_type_checkers(sections)
        if not checkers:
            raise ValueError("No tool sections found in bundled pyproject template.")
        for checker in type_checkers:
            checker_sections = sections_for_type_checker(sections, checker)
            if not checker_sections:
                raise ValueError(f"Type checker '{checker}' not found in template. Available options: {', '.join(checkers)}")
            selected_sections.extend(checker_sections)

    project_root = Path(project_dir).expanduser().resolve()
    scaffold_default(project_root)
    target = project_root / target_name
    config_path = project_root / "pyproject.toml"
    qprint(f"* Selected package: {selected.package} ({selected.version})", style=STYLE_NORMAL)
    _check_cancel(cancel_event)
    project_root.mkdir(parents=True, exist_ok=True)
    for section_header, section_text in selected_sections:
        _check_cancel(cancel_event)
        update_pyproject(config_path, section_header=section_header, section_text=section_text, force=force)
    if selected_sections:
        _check_cancel(cancel_event)
        write_optional_dependencies(config_path, package=selected, target=target_name)
    _check_cancel(cancel_event)
    ensure_gitignore_typings_with_mode(project_root, mode=gitignore_mode)
    _check_cancel(cancel_event)
    if cancel_event is None:
        install_stubs(selected, target=target)
    else:
        install_stubs(selected, target=target, cancel_event=cancel_event)
    _check_cancel(cancel_event)
    (project_root / source_location).mkdir(parents=True, exist_ok=True)
    if scaffold:
        create_scaffold(project_root, source_location, cancel_event)

    if "ty" in type_checkers:
        if cancel_event is None:
            time.sleep(1)
        elif cancel_event.wait(1):
            _check_cancel(cancel_event)
        build_ty_stdlib_typeshed(typings_dir=target, output_dir=project_root / _ty_typeshed_dir_name(target_name), clean=True)
    _check_cancel(cancel_event)
    qprint(_setup_summary(project_root, selected.package), style=STYLE_BOLD)


def main(argv: list[str] | None = None) -> int:
    qprint(f"mpstubs (version {__version__})", style=STYLE_BOLD)
    parser = cli_parser()
    args = parser.parse_args(argv)
    args.project_dir = str(Path(args.project_dir).expanduser())
    type_checker = normalize_type_checker_selection(args.type_checker)
    type_checkers = [type_checker] if type_checker else []
    checker_supplied = bool(args.type_checker and args.type_checker.strip())

    try:
        packages = _load_stub_packages()
    except (OSError, ValueError) as exc:
        parser.error(f"Could not load bundled package metadata: {exc}")

    if type_checkers:
        try:
            template = _load_pyproject_template()
        except (OSError, ValueError) as exc:
            parser.error(f"Could not load bundled pyproject template: {exc}")
        if not available_type_checkers(extract_tool_sections(render_pyproject(template, args.target))):
            parser.error("No tool sections found in bundled pyproject template.")

    try:
        default_scaffold = scaffold_default(args.project_dir)
        saved = read_project_stub_requirement(args.project_dir)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    package_name = args.package or (saved[0] if saved else None)
    version = args.version or (saved[1] if saved else None) or DEFAULT_STABLE_VERSION
    if not checker_supplied or not package_name:
        if not (sys.stdin.isatty() and sys.stdout.isatty()):
            parser.error("Insufficient CLI options provided, interactive form requires a TTY.")

        from .ui import SetupRequest, run_ui

        def apply(request: SetupRequest, emit: Callable[[str], None], cancel_event: threading.Event) -> None:
            token = _output.set(emit)
            try:
                apply_setup(
                    packages=packages,
                    package_name=request.package_name,
                    version=request.version,
                    project_dir=request.project_dir,
                    source_location=request.source_location,
                    target_name=args.target,
                    type_checkers=request.checkers,
                    gitignore_mode=request.gitignore_mode,
                    force=args.force,
                    scaffold=request.scaffold,
                    cancel_event=cancel_event,
                )
            finally:
                _output.reset(token)

        try:
            return run_ui(packages, args, apply)
        except (OSError, ValueError) as exc:
            parser.error(f"Could not initialize interactive UI: {exc}")

    try:
        apply_setup(
            packages=packages,
            package_name=package_name,
            version=version,
            project_dir=args.project_dir,
            source_location=DEFAULT_SOURCE_LOCATION,
            target_name=args.target,
            type_checkers=type_checkers,
            gitignore_mode=args.update_gitignore,
            force=args.force,
            scaffold=args.scaffold if args.scaffold is not None else default_scaffold,
        )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
