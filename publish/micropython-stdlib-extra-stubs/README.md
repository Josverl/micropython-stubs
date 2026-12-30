# micropython-stdlib-extra-stubs

Experimental version 0.0.1.dev0, generated with existing micropython-stubber helpers.
This is a library supplement, not a replacement for board and stdlib stubs.
Only a universal wheel is built; no source distribution is needed for normal installation.
Dependencies: micropython-stdlib-stubs>=1.29.0.
Dependencies are independent of the experimental distribution version and source revisions.
Edits to the output pyproject.toml are preserved on rebuild.

## Use

Build all manifests with `just build-lib`, or select this package with
`just build-lib --manifest path/to/micropython-stdlib-extra-stubs.py`.
Use `--manifest FILE_OR_FOLDER` to select a manifest or recursively discover a different tree.
Each manifest builds a separate package named after its filename without `.py`.
`--output FOLDER` sets the parent folder for all packages (default: `publish`).
For `micropython-lib-stubs`, upload the existing wheel with `just publish-lib-test`.
Other packages require an explicit upload command targeting their own wheel.
Set `UV_PUBLISH_TOKEN` to a TestPyPI token in your shell before publishing.
Credential setup is external to this experiment; the recipe delegates authentication to uv.
The publish recipe always targets `https://test.pypi.org/legacy/`, not production PyPI.
TestPyPI does not allow reusing an uploaded version/filename. Bump the version in
this package's pyproject.toml, or run the build script with `--version 0.0.1.dev1`.
Rebuilds preserve the existing package version unless `--version` overrides it.

Install the wheel with `uv pip install --target ./typings dist/*.whl`.
Configure your type checker to use `typings` as its stub path. Install compatible
board stubs in the same target first, then this collection. Overlapping modules
(notably logging and possibly board-frozen libraries) are replaced by this collection.
No Python runtime implementations are included.

Source-backed imports in this build: `argparse`, `base64`, `binascii`, `bisect`, `cmd`, `collections`, `collections.defaultdict`, `colorsys`, `contextlib`, `copy`, `curses.ascii`, `datetime`, `errno`, `fnmatch`, `functools`, `gzip`, `hashlib`, `hashlib._sha`, `hashlib._sha224`, `hashlib._sha256`, `hashlib._sha384`, `hashlib._sha512`, `heapq`, `hmac`, `html`, `inspect`, `itertools`, `keyword`, `locale`, `logging`, `mip`, `mip.__main__`, `operator`, `os`, `os.path`, `pathlib`, `pickle`, `pkg_resources`, `pkgutil`, `pprint`, `quopri`, `random`, `requests`, `shutil`, `stat`, `string`, `string.templatelib`, `tarfile`, `tarfile.write`, `tempfile`, `textwrap`, `threading`, `time`, `traceback`, `types`, `ucontextlib`, `unittest`, `unittest.__main__`, `uu`, `uuid`, `venv.__main__`, `warnings`, `zipfile`, `zlib`.
The manifest resolver includes dependencies; edit the manifest to expand the set.
The exact manifest, file inventory, commits, stubber version and enrichment coverage
are recorded in provenance.json. Source commits are not a firmware compatibility claim.
Before enrichment, each stub receives a module docstring identifying its source repository
and relative source location; enrichment may replace it with reference documentation.
For synthetic namespace initializers, locations refer to the contributing source folders.

## Limitations

Source-derived signatures may contain Any or incomplete types. Enrichment is applied
only where matching existing reference/doc stubs exist; zero matches is valid and
reported. Hardware APIs still require appropriate board stubs. No hardware execution
or completeness certification is implied. Building does not upload the package.

[UPSTREAM_NOTICES.md](./UPSTREAM_NOTICES.md) retains only source license and author comments.
[UPSTREAM_LICENSE.md](./UPSTREAM_LICENSE.md) contains micropython-lib's license texts.
