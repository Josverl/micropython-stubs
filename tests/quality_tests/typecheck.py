import json
import logging
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, List

import pytest
from mypy_gitlab_code_quality import generate_report as gitlab_report
from packaging.version import Version, InvalidVersion

if __package__:
    from .typecheck_mypy import check_with_mypy
    from .typecheck_pyrefly import check_with_pyrefly
    from .typecheck_ruff import check_with_ruff
    from .typecheck_ty import check_with_ty
    from .typecheck_zuban import check_with_zuban
else:
    from typecheck_mypy import check_with_mypy
    from typecheck_pyrefly import check_with_pyrefly
    from typecheck_ruff import check_with_ruff
    from typecheck_ty import check_with_ty
    from typecheck_zuban import check_with_zuban

log = logging.getLogger()

PYREFLY_SKIP = pytest.mark.skip(
    reason="Pyrefly custom-typeshed resolution/bootstrap compatibility is unresolved; see micropython-stubs-03j"
)

# Single source of truth for the linters exercised by the typecheck test suites
# (test_snippets.py::test_typecheck and test_stdlib_only.py::test_typecheck_stdlib_only).
# Stable, well supported linters are listed as plain strings; experimental / partially
# supported linters are wrapped in pytest.param with skip or xfail marks.
LINTER_PARAMS = [
    "pyright",
    "mypy",
    "ruff",
    pytest.param(
        "pyrefly",
        marks=PYREFLY_SKIP,
    ),
    pytest.param(
        "zuban",
        marks=pytest.mark.xfail(
            reason="Zuban support is experimental; see micropython-stubs-y1z, -y8v, and -996",
            strict=False,
        ),
    ),
    pytest.param(
        "ty",
        marks=pytest.mark.xfail(
            reason="ty support is experimental",
            strict=False,
        ),
    ),
]


def copy_config_files():
    # copy the config files from the __config folder to all check_* and feat_* folders
    # so that the typecheck can be run from the command line
    my_path = Path(__file__).parent.absolute()
    config_path = my_path / "_configs"
    for folder in list(my_path.glob("check_*")) + list(my_path.glob("feat_*")):
        # remove the old pyrightconfig.json if it exists
        if (folder / "pyrightconfig.json").exists():
            os.remove(folder / "pyrightconfig.json")
        for file in config_path.glob("*.*"):
            if not file.is_file() or file.name == "readme.md":
                continue
            try:
                shutil.copy(file, folder)
            except Exception as e:
                print(f"Could not copy {file} to {folder} : {e}")
                pass


def port_and_board(portboard):
    if "-" in portboard:
        port, board = portboard.split("-", 1)
    else:
        port, board = portboard, ""
    return port, board


def stub_ignore(line, version, port, board, linter, is_source=True, strict=False) -> bool:
    """
    Check if a typecheck error should be ignored based on the version of micropython , the port and the board
    the same syntax can be used in the source file or in the test case condition :

    format of the source line (is_source=True)
        import espnow # stubs-ignore: version<1.21.0 or not port.startswith('esp')

    or condition (is_source=False) line:
        version<1.21.0
        skip version<1.21.0 # skip prefix to helps human understanding / reading
        skip port.startswith('esp')

    When `strict` is set a malformed condition raises ValueError instead of being
    logged and silently treated as False.
    """
    if is_source:
        comment = line.rsplit("#")[-1].strip()
        if comment == "stubs: ignore":
            # new style stubs: ignore
            return True
        if comment == "stubs-ignore":
            # old style
            return True
        if not (comment.startswith("stubs-ignore") and ":" in comment):
            return False
        id, condition = comment.split(":")
        if id.strip() != "stubs-ignore":
            return False
        condition = condition.strip()
    else:
        condition = line.strip()
    if condition.lower().startswith("skip"):
        condition = condition[4:].strip()
    context = {}
    context["Version"] = Version
    context["version"] = Version(version) if version not in {"preview", "latest", "-"} else Version("9999.99.99")
    context["port"] = port
    context["board"] = board
    context["linter"] = linter

    try:
        # transform : version>=1.20.1 to version>=Version('1.20.1') using a regular expression
        condition = re.sub(r"(\d+\.\d+\.\d+)", r"Version('\1')", condition.strip())
        result = eval(condition, context)
        # print(f'stubs-ignore: {condition} -> {"Skip" if result else "Process"}')
    except Exception as e:
        if strict:
            raise ValueError(f"Incorrect stubs-ignore condition: `{condition}` caused: {e}") from e
        log.warning(f"Incorrect stubs-ignore condition: `{condition}`\ncaused: {e}")
        result = False
    else:
        if strict and not isinstance(result, bool):
            # a non-boolean result signals a truncated condition such as `skip version`
            raise ValueError(f"Incorrect stubs-ignore condition: `{condition}` does not evaluate to a bool")

    return bool(result)


def filter_issues(issues: List[Dict], version: str, *, linter: str, portboard: str = ""):
    port, board = portboard.split("-") if "-" in portboard else (portboard, "")
    for issue in issues:
        try:
            filename = Path(issue["file"])
            if filename.exists() and filename.is_file():
                with open(filename, "r", encoding="utf-8") as f:
                    lines = f.readlines()
                line = issue["range"]["start"]["line"]
                if len(lines) > line:
                    theline: str = lines[line]
                    # check if the line contains a stubs-ignore comment
                    if stub_ignore(theline, version, port, board, linter=linter):
                        issue["severity"] = "information"
        except KeyError as e:
            log.warning(f"Could not process issue: {e} \n{json.dumps(issues, indent=4)}")
    return issues


def run_typechecker(
    snip_path: Path,
    version: str,
    portboard: str,
    pytestconfig: pytest.Config,
    *,
    linter: str,
):
    """
    Run a static type checker against a path with validation code.

    Each test is expected to run in its own isolated workspace (see
    ``snip_path_fx`` in conftest.py), so no per-folder lock is required here.

    Args:
        snip_path (Path): The path to the project (isolated workspace).
        version (str): The version of the stubs.
        portboard (str): The portboard of the project.
        pytestconfig: The pytest configuration object.
        linter (str): The type-checker to use ("pyright", "mypy", "ruff", "pyrefly", "ty", ...).

    Returns:
        tuple: A tuple containing the information message and the number of errors found.
    """

    results = invoke_typechecker(snip_path, version, linter=linter)

    if not results or "generalDiagnostics" not in results:
        pytest.xfail(f"Could not run {linter} on {snip_path}")

    issues: List[Dict] = results["generalDiagnostics"]
    # for each of the issues - retrieve the line in the source file to inspect if has a trailing comment
    issues = filter_issues(issues, version, portboard=portboard, linter=linter)

    # log the errors  in the issues list so that pytest will capture the output
    for issue in issues:
        # log file:line:column?: message
        try:
            relative = Path(issue["file"]).relative_to(pytestconfig.rootpath).as_posix()
        except Exception:
            relative = issue["file"]
        # try to make a VSCode clickable link in the pytest output
        # Python style links: From "<path>", line <line>
        # <path>(<line>,<column>):<message>
        msg = f'"{relative}"({issue["range"]["start"]["line"] + 1},{issue["range"]["start"]["character"]}): {issue["message"]}'
        # caplog.messages.append(msg)
        if issue["severity"] == "error":
            log.error(msg)
        elif issue["severity"] == "warning":
            log.warning(msg)
        else:
            log.info(msg)

    info_msg = f"{linter} found {results['summary']['errorCount']} errors and {results['summary']['warningCount']} warnings in {results['summary']['filesAnalyzed']} files."
    errorcount = len([i for i in issues if i["severity"] == "error"])
    return info_msg, errorcount


def invoke_typechecker(snip_path: Path, version: str, *, linter: str, targets: tuple[str, ...] = ()) -> dict:
    """Run one supported checker and return its normalized diagnostic report."""
    if linter == "pyright":
        return check_with_pyright(snip_path)
    if linter == "mypy":
        patch = False
        try:
            if Version(version) < Version("1.24.1"):
                patch = True
        except InvalidVersion:
            # likely preview or stdlib
            pass
        return check_with_mypy(snip_path, patch=patch)
    if linter == "ruff":
        return check_with_ruff(snip_path)
    if linter == "pyrefly":
        return check_with_pyrefly(snip_path, targets=targets)
    if linter == "ty":
        return check_with_ty(snip_path)
    if linter == "zuban":
        return check_with_zuban(snip_path)
    raise NotImplementedError(f"Unknown linter {linter}")


# =====================================================================================


def check_with_pyright(snip_path: Path):
    # cmd = f"pyright --project {str(snip_path)} --outputjson"
    cmd = [sys.executable, "-m", "pyright", "--project", str(snip_path), "--outputjson"]
    results = {}

    # get the cwd
    cwd = Path.cwd()
    os.chdir(snip_path)
    try:
        # run pyright in the folder with the check_scripts to allow modules to import each other.
        result = subprocess.run(cmd, capture_output=True, cwd=str(snip_path), encoding="utf-8")
    except OSError as e:
        raise e
    finally:
        os.chdir(cwd)
    if result.returncode >= 2:
        assert 0, f"Pyright failed with returncode {result.returncode}: {result.stdout}\n{result.stderr}"
    try:
        results = json.loads(result.stdout)
    except Exception:
        assert 0, "Could not load pyright's JSON output..."
    return results
