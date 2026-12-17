"""
Update the micropython-stlib-stubs
- based on typeshed
- merged with (some) micropython documentation.`

"""

import json
import shutil
import subprocess
import time
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, List, Optional, Union

import libcst as cst
import rich_click as click
from loguru import logger as log
from mpflash.versions import clean_version, get_stable_mp_version
from packaging.version import Version
from stubber.codemod.enrich import enrich_file, enrich_folder
from stubber.codemod import stdlib as stdlib_codemod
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
        self.source = self.source or self.stub_name
        self.target = Path("stdlib") / (self.target or self.stub_name)


def _module_file(module: Path) -> Path:
    if module.is_dir():
        return module / "__init__.pyi"
    return module if module.suffix else module.with_suffix(".pyi")


def _transform_file(module: Path, transform: Callable[[str], str]) -> None:
    module = _module_file(module)
    log.debug(f"Transforming {module}")
    original = module.read_text(encoding="utf-8")
    try:
        updated = transform(original)
        if updated != original:
            cst.parse_module(updated)
    except (stdlib_codemod.StdlibTransformError, cst.ParserSyntaxError) as error:
        raise stdlib_codemod.StdlibTransformError(f"{module}: {error}") from error
    if updated != original:
        module.write_text(updated, encoding="utf-8")


def find_toplevel_vars(module: Path) -> set:
    """Find the top level variables defined in a module."""
    module = _module_file(module)
    if not module.exists():
        return set()
    return stdlib_codemod.collect_module_variables(module.read_text(encoding="utf-8"))


def update_module_vars(module: Path, keep: set):
    """
    Update the module top level  variables to only keep the ones
    in the `keep` set or starting with _ .
    """
    module = _module_file(module)
    preserve = MICROPYTHON_BUILTINS_TO_KEEP if module.stem == "builtins" else set()
    _transform_file(module, lambda source: stdlib_codemod.prune_module_variables(source, keep, preserve=preserve))


def promote_mp_available_from_conditionals(folder: Path):
    """Make marked MicroPython functions independent of host-platform guards."""
    candidates = (folder / "os/__init__.pyi", folder / "os/os.pyi", folder / "os.pyi")
    file_path = next((path for path in candidates if path.exists()), None)
    if file_path is not None:
        _transform_file(file_path, stdlib_codemod.promote_platform_functions)
    else:
        log.warning("Skipping platform promotion: os stub not found")


def _transform_optional_modules(folder: Path, modules: tuple[str, ...], transform: Callable[[str, str], str]) -> None:
    for module in modules:
        package_file = folder / module / "__init__.pyi"
        file_path = package_file if package_file.exists() else (folder / module).with_suffix(".pyi")
        if not file_path.exists():
            log.warning(f"Skipping optional {module} transform: {file_path} not found")
            continue
        _transform_file(file_path, lambda source: transform(source, module))


def add_type_ignore(folder: Path):
    """Attach type ignores to the selected declarations and imports."""
    _transform_optional_modules(
        folder,
        (
            "os",
            "asyncio/taskgroups",
            "asyncio/base_events",
            "asyncio/base_futures",
            "asyncio/events",
            "asyncio/runners",
            "_typeshed",
            "builtins",
            "collections",
            "io",
        ),
        stdlib_codemod.add_type_ignores,
    )


def comment_out_lines(folder: Path):
    """Suppress selected CPython-only declarations without text matching."""
    _transform_optional_modules(folder, ("asyncio", "os"), stdlib_codemod.suppress_unsupported)


def change_lines(folder: Path):
    """Hide the unsupported SSL factory and expose the supported wrapper."""
    _transform_optional_modules(folder, ("ssl",), lambda source, _: stdlib_codemod.patch_ssl(source))


def patch_sys_implementation(dist_stdlib_path: Path):
    """Patch sys.implementation typing to align with MicroPython runtime behavior."""
    sys_stub = dist_stdlib_path / "stdlib/sys/__init__.pyi"
    if not sys_stub.exists():
        log.warning(f"Could not patch sys.implementation, file not found: {sys_stub}")
        return

    _transform_file(sys_stub, stdlib_codemod.patch_sys_implementation)


def patch_micropython_builtins(reference_path: Path, dist_stdlib_path: Path):
    """Expose MicroPython-specific names through the custom stdlib builtins module."""
    builtins_stub = dist_stdlib_path / "stdlib/builtins.pyi"
    source_stub = reference_path / "_mpy_shed/_mpy_builtins.pyi"
    if not builtins_stub.exists():
        log.warning(f"Could not patch MicroPython builtins, file not found: {builtins_stub}")
        return
    if not source_stub.exists():
        raise FileNotFoundError(f"MicroPython builtins source not found: {source_stub}")

    declarations = source_stub.read_text(encoding="utf-8")
    _transform_file(builtins_stub, lambda source: stdlib_codemod.patch_builtins(source, declarations))


def patch_micropython_io(dist_stdlib_path: Path):
    """Restore stream inheritance lost when docstub-only classes are merged."""
    io_stub = dist_stdlib_path / "stdlib/io.pyi"
    if not io_stub.exists():
        log.warning(f"Could not patch MicroPython io, file not found: {io_stub}")
        return

    _transform_file(io_stub, stdlib_codemod.patch_io)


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

    _transform_file(asyncio_init, stdlib_codemod.patch_asyncio)


def apply_micropython_patches(reference_path: Path, dist_stdlib_path: Path):
    """Apply deterministic MicroPython-specific patches after stdlib generation."""
    patch_micropython_builtins(reference_path, dist_stdlib_path)
    patch_micropython_io(dist_stdlib_path)
    patch_sys_implementation(dist_stdlib_path)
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

    _transform_file(typing_stub, stdlib_codemod.patch_typing)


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
        result = enrich_folder(
            source_path,  # source
            target_path,  # desr
            show_diff=show_diff,
            write_back=write_back,
            ext=".pyi",
            copy_params=True,
            copy_docstr=True,
        )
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
    """Set the module's public exports without rewriting unrelated lists."""
    _transform_file(module_path, lambda source: stdlib_codemod.set_module_all(source, boost.all))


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
    apply_micropython_patches(reference_path, dist_stdlib_path)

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
