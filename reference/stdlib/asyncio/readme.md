# micropython-stdlib asyncio

This is a hand edited version of the [asyncio](https://docs.python.org/3/library/asyncio.html) library for MicroPython.
It is a subset of the original library, and is not a complete implementation. It is intended to be used with MicroPython.

It is packaged as part of the `micropython-stdlib-stubs` type-stub package.

The generic `Queue`, `QueueEmpty`, and `QueueFull` API targets MicroPython v1.30+
(`upstream/master` at `483a622c44df09ef52c32381fddf0a32d605b9fd`).
`__init__.pyi` exports the MicroPython queue signatures through `micropython.pyi`
from the singular runtime submodule `queue.pyi`. The plural `queues.pyi` remains
a CPython-compatibility extra, not a MicroPython runtime submodule.

The public namespace also takes `sleep`, `sleep_ms`, `create_task`, `run`,
`wait_for`, `wait_for_ms`, `open_connection`, and `start_server` from
`micropython.pyi`. Their native MicroPython argument contracts replace the
CPython-derived public function signatures without copying or replacing the
existing `Task`, `StreamReader`, `StreamWriter`, or `Server` nominal types.
In particular, `wait_for` accepts `timeout=` but not `aw=`, and `start_server`
accepts `host=` and `port=` but not `cb=`.

The existing nominal classes and annotations are retained. The `StreamReader`
and `StreamWriter` input boundaries, loop coroutine/error-handler boundaries,
and `Lock.__aexit__` now reflect the native positional-only contracts. CPython
compatibility-only members and defaults are otherwise unchanged; a self-only
marker does not justify changing unrelated methods. The Python fallback Task
reference represents MicroPython's iterator-based awaiting with the established checker-facing
`__await__` convention, also used by the native Task reference. Consequently a
checker permits direct `task.__await__()` calls although the runtime implements
awaiting through `__iter__`; standard Python typing cannot express awaitability
while forbidding that direct member access.

`reference/micropython/asyncio` is copied into docstubs, but normal merged
firmware packages remove asyncio and use this stdlib package instead. Both
reference inputs therefore declare the queue API. They must be regenerated
and packaged before installed stubs change; this is not a firmware availability
guard for older releases. The upstream WebAssembly manifest also includes
`queue.py`, with its port-specific scheduler and eager package exports replacing
the native scheduler and lazy exports. Preserve those port overlays when
generating stubs; native core positional-only signatures do not describe the
WebAssembly scheduler.

