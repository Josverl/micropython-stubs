# https://just.systems

# Set shell for Windows OSs:
set windows-shell := ["pwsh.exe", "-NoLogo", "-Command"]
# use uv for [script] tasks:
set script-interpreter := ['uv', 'run', '--script']

default:
    @just --list

init:
    stubber clone

sync:
    uv sync --extra test 

alias docs := docstubs
docstubs v="stable":
    stubber docstubs --version {{v}}

stdlib v="stable":
    python publish/micropython-stdlib-stubs/build.py --version {{v}}

[script]
store_pypi_token:
    # /// script
    # requires-python = ">=3.9"
    # dependencies = ["keyring"]
    # ///
    import getpass
    import keyring

    token = getpass.getpass("PyPI API token: ").strip()
    if not token:
        raise SystemExit("No PyPI API token entered")

    keyring.set_password("pypi", "uv_publish", token)
    print("PyPI API token stored in the system keyring")

[script]
publish_stdlib:
    # /// script
    # requires-python = ">=3.9"
    # dependencies = ["keyring"]
    # ///
    import keyring
    import subprocess
    import sys
    print(f"Publishing micropython-stdlib-stubs to pypi")
    token = keyring.get_password("pypi", "uv_publish")
    if not token:
        sys.exit(f"No pypi token found in keyring")

    subprocess.run(
        ["uv", "publish", "--token", token, ],
        check=True,
        cwd="publish/micropython-stdlib-stubs",
    )

# Publish mpstubs from the latest origin/main using its committed version.
[script]
release-mpstubs:
    import ast
    import subprocess
    import sys

    subprocess.run(["git", "fetch", "origin", "main"], check=True)
    commit = subprocess.check_output(["git", "rev-parse", "FETCH_HEAD^{commit}"], text=True).strip()
    source = subprocess.check_output(
        ["git", "show", f"{commit}:tools/mpstubs/src/mpstubs/__init__.py"], text=True
    )
    assignments = [
        node.value for node in ast.parse(source).body
        if isinstance(node, ast.Assign)
        and any(isinstance(target, ast.Name) and target.id == "__version__" for target in node.targets)
    ]
    if len(assignments) != 1 or not isinstance(assignments[0], ast.Constant) or not isinstance(assignments[0].value, str):
        sys.exit("Could not read the mpstubs version from origin/main.")
    version = assignments[0].value
    tag = f"mpstubs-v{version}"
    subprocess.run(["git", "tag", "-a", tag, commit, "-m", f"Release mpstubs {version}"], check=True)
    subprocess.run(["git", "push", "origin", f"refs/tags/{tag}"], check=True)

# do all steps to build stubs for all ports and boards for a specific version (default: stable)
do-all v="stable":
    @just docstubs {{v}}
    @just stdlib {{v}}
    @just frozen {{v}}
    @just merge-all {{v}}
    @just build-all {{v}}

frozen v="stable":
    stubber frozen --version {{v}}

merge-all v="stable":
    stubber merge --port all --board all --version {{v}}
 
build-all v="stable":
    stubber build --port all --board all --version {{v}}

# Publish all (changed) packaged for a version 
publish-all v="stable":
    stubber publish --port all --board all --version {{v}}
    echo "Updating stub-packages.json from database"
    uv run data/package_db_to_json.py
    # commit the updated package database 
    # and add a tag for the version
    git add ./data
    git commit -m "Update package database after publishing {{v}}"
    git tag {{v}}
    git push --tags
    git push

# build stubs for a specific port
port p="rp2" v="stable" b="all":
    stubber docstubs --version {{v}}
    stubber get-frozen --version {{v}}
    stubber merge --port {{p}} --board {{b}} --version {{v}}
    stubber build --port {{p}} --board {{b}} --version {{v}}

update-stubs v="stable":
    @just port all {{v}} all
    @just stdlib {{v}}

# install all supported type-checkers and linters into the active venv (uv)
install-linters:
    uv pip install pyright mypy ruff pyrefly ty

# clear installed stub caches without running tests or clearing other pytest data
[script]
clear-cache:
    import shutil
    from pathlib import Path

    cache_dir = Path(".pytest_cache/d").resolve()
    for path in sorted(cache_dir.glob("typings_*_stub_*")):
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
            print(f"Removed {path}")

fixup_pyscript v="1.29.0" f="1_29_0":
    stubber merge --version {{v}} --port webassembly
    # Now copy additional PyScript stubs for the webassembly-pyscript variant
    copy reference\pyscript\display.pyi stubs\micropython-v{{f}}-webassembly-pyscript-merged
    copy reference\pyscript\events.pyi stubs\micropython-v{{f}}-webassembly-pyscript-merged
    copy reference\pyscript\fetch.pyi stubs\micropython-v{{f}}-webassembly-pyscript-merged
    copy reference\pyscript\ffi.pyi stubs\micropython-v{{f}}-webassembly-pyscript-merged
    copy reference\pyscript\flatted.pyi stubs\micropython-v{{f}}-webassembly-pyscript-merged
    copy reference\pyscript\magic_js.pyi stubs\micropython-v{{f}}-webassembly-pyscript-merged
    copy reference\pyscript\media.pyi stubs\micropython-v{{f}}-webassembly-pyscript-merged
    copy reference\pyscript\polyscript.pyi stubs\micropython-v{{f}}-webassembly-pyscript-merged
    copy reference\pyscript\storage.pyi stubs\micropython-v{{f}}-webassembly-pyscript-merged
    copy reference\pyscript\util.pyi stubs\micropython-v{{f}}-webassembly-pyscript-merged
    copy reference\pyscript\web.pyi stubs\micropython-v{{f}}-webassembly-pyscript-merged
    copy reference\pyscript\websocket.pyi stubs\micropython-v{{f}}-webassembly-pyscript-merged
    copy reference\pyscript\workers.pyi stubs\micropython-v{{f}}-webassembly-pyscript-merged

    # Refresh the complete pyscript package, including context and __init__.
    Copy-Item reference\pyscript\*.pyi stubs\micropython-v{{f}}-webassembly-pyscript-merged\pyscript -Force

    stubber build --version {{v}} --port webassembly

# run all snippet quality tests (pass extra pytest args, e.g. `just test --cache-clear`)
test *PARAMS:
    pytest -m snippets {{PARAMS}}

# run snippet tests for the current stable release only
test-stable *PARAMS:
    pytest -m snippets --stable-only {{PARAMS}}

# run snippet tests for the most recent preview build
test-preview *PARAMS:
    pytest -m snippets --preview-only {{PARAMS}}

# run snippet tests for the last 3 stable major.minor releases
test-recent *PARAMS:
    pytest -m snippets --recent-majors {{PARAMS}}

# run snippet tests for a single linter (pyright|mypy|ruff|pyrefly|ty) on the stable release
test-linter linter="pyright" *PARAMS:
    pytest -m snippets --stable-only -k "{{linter}}" {{PARAMS}}

# run snippet tests for a specific version (e.g. `just test-version v1.28.0`)
test-version version="v1.28.0" *PARAMS:
    pytest -m snippets -k "{{version}}" {{PARAMS}}

release version commit :
    git tag {{version}} {{commit}}
    git push origin {{version}}
    gh release create {{version}} --title "MicroPython Stubs {{version}}" --draft --generate-notes

# run community test 
ct cat="micropython-lib" mode="offline" *PARAMS: 
    uv run python -m tests.quality_tests.ecosystem.cli --catalog {{cat}} --report --version 1.29.0 --checker pyright --checker mypy --cache-mode {{mode}} {{PARAMS}}

mbct pkg="usb-device-keyboard":
    stubber docstubs  --version stable
    stubber merge --port esp32 --board esp32_generic_s3  --version stable
    stubber build --port esp32 --board esp32_generic_s3  --version stable
    @just single {{pkg}}
    
single pkg="github:micropython/micropython-lib/micropython/aioespnow":
    uv run python -m tests.quality_tests.ecosystem.cli --package {{pkg}} --version v1.29.0 --portboard esp32-esp32_generic_s3 --checker pyright --checker mypy --stub-source local --no-stub-cache --cache-mode offline