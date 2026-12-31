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

The documentation merge keeps the typeshed parameter annotations for
`hasattr` and `isinstance` while adding MicroPython docstrings.

## There are two possible reasons to rebuild 
 1. Rebuild in order to update from the reference-stubs or ducument-stubs. This will use the same typeshed stubs, and infuse or enrich them with new information from MicroPython.
 2. Rebuild in order to update to a newer version of theof the typeshedrepo.for this you will need to manually advance the typeset repo to a newer version. Perhaps the newest versionand then rerun the update script it might be that due to the changes in the base 5 stubs that you'll need to make updates to the updatescript in order to accommodate for that.

For MicroPython 1.29 and later, the build uses positional-only `str`, `bytes`,
and `bytearray` codec constructors. `str` and `bytes` advertise the portable
codec names `utf-8`, `utf8`, and `ascii`; the `bytearray` constructor does not
validate the encoding name. The generated builtins also omit `int.bit_length()`,
`str.ljust()`, and `str.rjust()`, which MicroPython does not implement.

List slice assignment accepts a list or tuple, not an arbitrary iterable.
On builds that support bytearray slice assignment, its source must be
`bytes`, `bytearray`, an array, or a memoryview with compatible element size.
The generated `array` and `bytearray` types remain `Sequence`s but are no
longer `MutableSequence`s: indexed assignment works, but `del a[i]` and
`del a[i:j]` do not. Numeric `in` checks on these types raise
`NotImplementedError`; use a loop to search elements instead. Bytearray
still supports searching for a byte substring, such as `b"ab" in data`.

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




