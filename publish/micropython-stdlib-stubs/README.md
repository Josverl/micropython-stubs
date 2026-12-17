# micropython-stdlib-stubs
A limited size copy of typesheds stdlib directory. 
https://github.com/python/typeshed/tree/main/stdlib

This is used as a dependency in the micropython-*-stub packages to allow overriding of some of the stdlib modules with MicroPython specific implementations.

MicroPython specific updates to:
- collections

If you have suggestions or find any issues with the stubs, please report them in the [MicroPython-stubs Discussions](https://github.com/Josverl/micropython-stubs/discussions)

For an overview of  Micropython Stubs please see: https://micropython-stubs.readthedocs.io/en/main/ 
 * List of all stubs : https://micropython-stubs.readthedocs.io/en/main/firmware_grp.html

## Building 

This is a short description of the steps taken to create or update the stubs for the micropython-stdlib-stubs distribution.
this package is built using `uv build` and published using `uv publish`.

### Transformation architecture

`build.py` remains the entry point for selecting inputs, copying typeshed and
reference files, running the ordered build stages, and building or publishing
the package. Python declarations are transformed with LibCST through
`stubber.codemod.stdlib`; documentation enrichment continues to use
`stubber.codemod.enrich`. The shared transforms do not depend on this repository's
directory layout or publishing database.

Development requires the matching micropython-stubber checkout containing
`stubber.codemod.stdlib`. From this repository's root, use the existing environment:

```bash
uv pip install --python .venv/bin/python --no-deps -e ../micropython-stubber
uv run --no-sync python publish/micropython-stdlib-stubs/build.py --version v1.29.0 --no-publish
```

On Windows, use `.venv/Scripts/python.exe` for the interpreter argument.
Until these helpers are released, an older installed stubber is not sufficient.
Once released, the dependency minimum must include that release before this build
can be used without the sibling checkout.

The refactor preserves typing APIs, overloads, exports, and type-checker
directives; formatting is not a compatibility guarantee. Required declarations
that are missing or ambiguous fail with an error rather than silently producing
an incomplete patch. Deliberately optional modules retain warning/skip behavior.
Pruning and platform-promotion corrections must have focused regression tests
and explicit compatibility accounting.

On the pinned v1.29.0 comparison inputs, the intentional API correction is that
`os.sep` is retained from the firmware stub. Module-stem lookup now resolves
`os.pyi` instead of silently ignoring that firmware input. Additional regression
cases cover multiline declarations/exports, unrelated string literals, and
safe promotion of marked functions without exposing unmarked declarations.

Run script regressions from the repository root:

```bash
uv run pytest tests/scripts/test_build_stdlib.py -n 0
uv run pytest tests/quality_tests/test_stdlib_only.py -m snippets -k "local and (pyright or mypy)" --no-cache -n 0
```

For parity validation, build the old and new implementations in isolated
directories using the same pinned typeshed, docstubs, firmware stubs, reference
files, and tools. Compare file inventories and parsed declarations, and check
directive comments separately: an AST-only comparison cannot validate ignores.
Compare unpacked wheel contents rather than archive timestamps. Do not rebuild
over unrelated generated changes just to perform the comparison.

## There are two possible reasons to rebuild 
 1. Rebuild in order to update from the reference-stubs or ducument-stubs. This will use the same typeshed stubs, and infuse or enrich them with new information from MicroPython.
 2. Rebuild in order to update to a newer version of theof the typeshedrepo.for this you will need to manually advance the typeset repo to a newer version. Perhaps the newest versionand then rerun the update script it might be that due to the changes in the base 5 stubs that you'll need to make updates to the updatescript in order to accommodate for that.

*Steps*
 - clone the typeshed repository
    ```bash	
    cd repos
    git clone https://github.com/python/typeshed.git
    cd typeshed
    git checkout <commit-hash>
    ```
- update the version in pyproject toml to the new version ( .postnn)

- from the publish/micropython-stdlib-stubs directory, build and publish the
  package. The script records the published version in `data/all_packages.db`
  only after a successful upload.
    ```bash
    python build.py --publish
    ```

- refresh the package index from the repository root with
  `python data/package_db_to_json.py`.

- commit the changes to the micropython-stdlib-stubs repository

## asyncio notes 
## asyncio
- no _asyncio.pyi stubs to avoid conflict with stdlib re-use

- Generators 
    are not values - but are always callables, or coroutines
    so rewrite 
    `open_connection: Generator  ## = <generator>`
    to 
    `async def open_connection () -> Callable[..., Awaitable[Tuple[StreamReader, StreamWriter]]]`
    or similar 


## Publish to PyPi

Publish using `python build.py --publish` so the package database is updated.
To recover published history, run `python build.py --sync-history`, then run
`python data/package_db_to_json.py` from the repository root. Yanked releases
remain in the database but are not included in the exported package index.




