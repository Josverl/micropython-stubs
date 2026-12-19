"""Consumer checks for the native v1.30 asyncio reference and stdlib queue overlay."""

import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import textwrap

import pytest

ROOT = Path(__file__).resolve().parents[2]

QUEUE_POSITIVE = """
from asyncio import Queue, QueueEmpty, QueueFull
from asyncio.queue import Queue as RuntimeQueue, QueueEmpty as RuntimeQueueEmpty, QueueFull as RuntimeQueueFull
from typing_extensions import assert_type

class Item:
    pass

async def consume() -> None:
    queue = Queue[Item](maxsize=2)
    assert_type(queue, RuntimeQueue[Item])
    assert_type(QueueEmpty(), RuntimeQueueEmpty)
    assert_type(QueueFull(), RuntimeQueueFull)
    assert_type(queue.maxsize, int)
    queue.maxsize = 3
    assert_type(queue.qsize(), int)
    assert_type(queue.empty(), bool)
    assert_type(queue.full(), bool)
    assert_type(queue.put_nowait(Item()), None)
    assert_type(await queue.put(Item()), None)
    assert_type(queue.get_nowait(), Item)
    assert_type(await queue.get(), Item)
    assert_type(queue.task_done(), None)
    assert_type(await queue.join(), None)
    unbounded = Queue[str]()
    positional = Queue[str](2)
    assert_type(unbounded.get_nowait(), str)
    assert_type(positional.get_nowait(), str)
    empty: Exception = QueueEmpty()
    full: Exception = QueueFull()
"""

NATIVE_POSITIVE = """
from asyncio import (
    CancelledError, Event, Lock, StreamReader, StreamWriter, Task,
    ThreadSafeFlag, TimeoutError, create_task, current_task, gather,
    get_event_loop, new_event_loop, open_connection, run, sleep, sleep_ms,
    start_server, wait_for, wait_for_ms,
)
from asyncio.core import IOQueue, Loop
from asyncio.stream import Stream, stream_awrite
from asyncio.task import Task as FallbackTask, TaskQueue
from typing_extensions import assert_type

async def answer() -> int:
    return 42

async def keywords(stream: Stream) -> None:
    event = Event()
    assert_type(event.is_set(), bool)
    lock = Lock()
    assert_type(lock.locked(), bool)
    flag = ThreadSafeFlag()
    assert_type(flag.clear(), None)
    await wait_for(answer(), timeout=1)
    await wait_for_ms(answer(), timeout=1000)
    await start_server(None, host="localhost", port=8080, backlog=2, ssl=None)
    open_connection(host="localhost", port=8080, ssl=None, server_hostname=None)
    await stream_awrite(stream, b"data", off=1, sz=2)
    await gather(answer(), return_exceptions=True)
    await sleep(0)
    await sleep_ms(0)
    get_event_loop(runq_len=0, waitq_len=0)
    Loop.create_task(answer())
    get_event_loop().create_task(answer())
    Loop.set_exception_handler(None)
    get_event_loop().set_exception_handler(None)
    Loop.default_exception_handler(Loop, {})
    assert_type(run(answer()), int)
    task = FallbackTask(answer(), None)
    assert_type(await task, int)
    wider_task: FallbackTask[object] = task
    assert_type(wider_task.done(), bool)
    assert_type(await create_task(answer()), int)
    queue = TaskQueue()
    queue.push(task, 0)
    queue.remove(task)
"""

# Every marked line must produce an error, without suppressing any diagnostics.
QUEUE_NEGATIVE = """
from asyncio import Queue

async def invalid() -> None:
    queue = Queue[int]()
    queue.put_nowait("bad")  # error
    await queue.put("bad")  # error
    queue.put_nowait(v=1)  # error
    await queue.put(v=1)  # error
    queue.put_nowait(item=1)  # error
    await queue.get(0)  # error
    await queue.join(0)  # error
    queue.task_done(0)  # error
    queue.maxsize = "bad"  # error
    Queue[int](maxsize="bad")  # error
    queue.shutdown()  # error
"""

NATIVE_NEGATIVE = """
from asyncio import Event, Lock, ThreadSafeFlag, create_task, run, sleep, sleep_ms, start_server, wait_for, wait_for_ms
from asyncio.core import IOQueue, Loop, run_until_complete
from asyncio.stream import Stream, stream_awrite
from asyncio.task import Task, TaskQueue

async def answer() -> int:
    return 42

async def invalid_native(stream: Stream, event: Event, flag: ThreadSafeFlag, lock: Lock) -> None:
    await sleep(t=0)  # error
    await sleep_ms(t=0)  # error
    await sleep_ms(0, sgen=None)  # error
    create_task(coro=answer())  # error
    run(coro=answer())  # error
    run_until_complete(main_task=None)  # error
    await wait_for(aw=answer(), timeout=1)  # error
    await wait_for_ms(aw=answer(), timeout=1)  # error
    await start_server(cb=None, host="localhost", port=8080)  # error
    stream.read(n=1)  # error
    stream.readinto(buf=bytearray(1))  # error
    stream.readexactly(n=1)  # error
    stream.write(buf=b"x")  # error
    stream.get_extra_info(v="peername")  # error
    await stream_awrite(stream, buf=b"x")  # error
    Event.set(self=event)  # error
    ThreadSafeFlag.ioctl(flag, req=3, flags=1)  # error
    Lock.release(self=lock)  # error
    IOQueue().queue_read(s=None)  # error
    Loop.create_task(coro=answer())  # error
    Loop.set_exception_handler(handler=None)  # error
    Loop.default_exception_handler(Loop, context={})  # error
    task = Task(coro=answer())  # error
    Task(answer(), globals={})  # error
    TaskQueue().push(Task(answer()), key=0)  # error
    TaskQueue().remove(v=Task(answer()))  # error
    Task.done(self=Task(answer()))  # error
"""

STDLIB_POSITIVE = """
from asyncio import (
    StreamReader, StreamWriter, Task, create_task, open_connection,
    run, sleep, sleep_ms, start_server, wait_for, wait_for_ms,
)
from asyncio.base_events import Server
from asyncio.streams import StreamReader as ExistingReader, StreamWriter as ExistingWriter

async def result() -> int:
    return 42

async def connected(reader: StreamReader, writer: StreamWriter) -> None:
    assert_type(reader, ExistingReader)
    assert_type(writer, ExistingWriter)
    assert_type(await reader.read(1), bytes)
    assert_type(await writer.drain(), None)

async def public_contracts() -> None:
    assert_type(await wait_for(result(), timeout=1), int)
    assert_type(await wait_for(result(), timeout=None, sleep=sleep), int)
    assert_type(await wait_for_ms(result(), timeout=1000), int)
    assert_type(await start_server(connected, host="localhost", port=8080, backlog=2, ssl=None), Server)
    assert_type(await open_connection(host="localhost", port=8080, ssl=None, server_hostname=None), tuple[StreamReader, StreamWriter])
    assert_type(create_task(result()), Task[int])
    assert_type(run(result()), int)
    await sleep(0.1)
    await sleep_ms(1)
"""

STDLIB_NEGATIVE = """
from asyncio import StreamReader, StreamWriter, create_task, open_connection, run, sleep, sleep_ms, start_server, wait_for, wait_for_ms

async def result() -> int:
    return 42

async def connected(reader: StreamReader, writer: StreamWriter) -> None:
    pass

async def invalid_public() -> None:
    await wait_for(aw=result(), timeout=1)  # error
    await wait_for(fut=result(), timeout=1)  # error
    await wait_for_ms(aw=result(), timeout=1000)  # error
    await start_server(cb=connected, host="localhost", port=8080)  # error
    await start_server(client_connected_cb=connected, host="localhost", port=8080)  # error
    await start_server(connected, host="localhost", port=8080, limit=1024)  # error
    await sleep(t=0)  # error
    await sleep(delay=0)  # error
    await sleep_ms(t=0)  # error
    create_task(coro=result())  # error
    create_task(result(), name="unsupported")  # error
    run(coro=result())  # error
    run(result(), debug=True)  # error
    await open_connection()  # error
"""

STDLIB_MEMBERS_POSITIVE = """
from asyncio import AbstractEventLoop, BaseEventLoop, Lock
from socket import socket

async def public_members(
    reader: StreamReader, writer: StreamWriter, loop: AbstractEventLoop, base: BaseEventLoop, lock: Lock, sock: socket
) -> None:
    assert_type(StreamReader(sock), StreamReader)
    assert_type(StreamWriter(sock), StreamWriter)
    assert_type(await reader.read(), bytes)
    assert_type(await reader.read(1), bytes)
    assert_type(await reader.readexactly(1), bytes)
    assert_type(await reader.readinto(bytearray(4)), int)
    assert_type(writer.write(b"data"), None)
    await writer.awrite(b"data")
    await writer.awrite(b"data", off=1, sz=2)
    writer.get_extra_info("peername")
    assert_type(loop.run_until_complete(result()), int)
    assert_type(loop.create_task(result()), Task[int])
    loop.set_exception_handler(None)
    loop.default_exception_handler({})
    loop.call_exception_handler({})
    assert_type(base.run_until_complete(result()), int)
    assert_type(base.create_task(result()), Task[int])
    base.set_exception_handler(None)
    base.default_exception_handler({})
    base.call_exception_handler({})
    async with lock:
        pass
    await lock.__aexit__(None, None, None)
    task = Task(result(), None)
    assert_type(await task, int)
    assert_type(task.done(), bool)
    assert_type(task.cancel(), bool)
"""

STDLIB_MEMBERS_NEGATIVE = """
from asyncio import AbstractEventLoop, BaseEventLoop, Lock

async def invalid_members(
    reader: StreamReader, writer: StreamWriter, loop: AbstractEventLoop, base: BaseEventLoop, lock: Lock
) -> None:
    await reader.read(n=1)  # error
    await reader.readexactly(n=1)  # error
    await reader.readinto(buf=bytearray(4))  # error
    writer.write(data=b"data")  # error
    await writer.awrite(data=b"data")  # error
    writer.get_extra_info(name="peername")  # error
    StreamReader(transport=None)  # error
    StreamWriter(None, protocol=None)  # error
    loop.run_until_complete(future=result())  # error
    loop.create_task(coro=result())  # error
    loop.set_exception_handler(handler=None)  # error
    loop.default_exception_handler(context={})  # error
    loop.call_exception_handler(context={})  # error
    base.run_until_complete(future=result())  # error
    base.create_task(coro=result())  # error
    base.set_exception_handler(handler=None)  # error
    base.default_exception_handler(context={})  # error
    base.call_exception_handler(context={})  # error
    await lock.__aexit__(exc_type=None, exc=None, tb=None)  # error
"""


def _isolated_inputs(workspace: Path, surface: str) -> None:
    typings = workspace / "typings"
    asyncio = typings / "asyncio"
    if surface == "native":
        shutil.copytree(ROOT / "reference/micropython/asyncio", asyncio)
        shutil.copytree(ROOT / "reference/micropython/_asyncio", typings / "_asyncio")
    else:
        assembly = runpy.run_path(str(ROOT / "publish/micropython-stdlib-stubs/build.py"), run_name="asyncio_reference_test")
        distribution = workspace / "distribution"
        assembly["update_asyncio_manual"](ROOT / "reference", distribution)
        assembly["patch_asyncio_support"](ROOT / "reference", distribution)
        shutil.copytree(distribution / "stdlib/asyncio", asyncio)
        shutil.copy2(distribution / "stdlib/_asyncio.pyi", typings / "_asyncio.pyi")


def _check(workspace: Path, checker: str, source: str) -> tuple[int, set[tuple[str, int, str]], str]:
    (workspace / "consumer.py").write_text(source, encoding="utf-8")
    (workspace / "pyrightconfig.json").write_text(
        json.dumps({"include": ["consumer.py"], "stubPath": "typings", "typeCheckingMode": "standard", "pythonVersion": "3.10"}),
        encoding="utf-8",
    )
    (workspace / "mypy.ini").write_text("[mypy]\nmypy_path = typings\npython_version = 3.10\n", encoding="utf-8")
    executable = Path(sys.executable).with_name(checker)
    command = [str(executable if executable.exists() else checker)]
    if checker == "pyright":
        command += ["--project", "pyrightconfig.json", "--outputjson"]
    else:
        command += ["--config-file", "mypy.ini", "--show-error-codes", "--no-error-summary", "--no-pretty", "consumer.py"]
    result = subprocess.run(
        command, cwd=workspace, env={**os.environ, "MYPYPATH": str(workspace / "typings")}, capture_output=True, text=True, timeout=60
    )
    assert result.returncode in (0, 1), result.stdout + result.stderr
    if checker == "pyright":
        diagnostics = [item for item in json.loads(result.stdout)["generalDiagnostics"] if item["severity"] == "error"]
        errors = {(Path(item["file"]).name, item["range"]["start"]["line"] + 1, item["message"]) for item in diagnostics}
    else:
        errors = set()
        for line in result.stdout.splitlines():
            if ": error:" in line:
                filename, number, message = line.split(":", 2)
                errors.add((Path(filename).name, int(number), message))
    return result.returncode, errors, result.stdout + result.stderr


@pytest.fixture(scope="session")
def stdlib_baseline(tmp_path_factory: pytest.TempPathFactory) -> dict[str, set[tuple[str, int, str]]]:
    """Measure unchanged compatibility-module defects with the new overlay absent."""
    workspace = tmp_path_factory.mktemp("asyncio-baseline")
    _isolated_inputs(workspace, "stdlib")
    package = workspace / "typings/asyncio"
    (package / "micropython.pyi").write_text("", encoding="utf-8")
    changed = {"__init__.pyi", "micropython.pyi", "queue.pyi", "streams.pyi", "events.pyi", "base_events.pyi", "locks.pyi"}
    return {
        checker: {error for error in _check(workspace, checker, "import asyncio\n")[1] if error[0] not in changed}
        for checker in ("pyright", "mypy")
    }


@pytest.mark.parametrize("checker", ["pyright", "mypy"])
@pytest.mark.parametrize("surface", ["native", "stdlib"])
@pytest.mark.parametrize("valid", [True, False], ids=["positive", "negative"])
def test_asyncio_v130_consumers(
    tmp_path: Path, checker: str, surface: str, valid: bool, stdlib_baseline: dict[str, set[tuple[str, int, str]]]
) -> None:
    _isolated_inputs(tmp_path, surface)
    source = QUEUE_POSITIVE if valid else QUEUE_NEGATIVE
    source += (NATIVE_POSITIVE if valid else NATIVE_NEGATIVE) if surface == "native" else (STDLIB_POSITIVE if valid else STDLIB_NEGATIVE)
    if surface == "stdlib":
        source += STDLIB_MEMBERS_POSITIVE if valid else STDLIB_MEMBERS_NEGATIVE
    source = textwrap.dedent(source)
    returncode, diagnostics, output = _check(tmp_path, checker, source)
    baseline = stdlib_baseline[checker] if surface == "stdlib" else set()
    errors = {(filename, line) for filename, line, _ in diagnostics - baseline}
    expected = set() if valid else {("consumer.py", i) for i, line in enumerate(source.splitlines(), 1) if "# error" in line}
    assert errors == expected, output
    assert returncode == (1 if diagnostics else 0), output
