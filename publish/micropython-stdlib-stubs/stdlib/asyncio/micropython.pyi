from _asyncio import Task as _Task
from collections.abc import Awaitable as _Awaitable
from collections.abc import Callable as _Callable
from collections.abc import Generator as _Generator
from ssl import SSLContext as _SSLContext
from typing import Any as _Any
from typing import TypeVar as _TypeVar

from . import _CoroutineLike
from .base_events import Server as _Server
from .queue import Queue as Queue
from .queue import QueueEmpty as QueueEmpty
from .queue import QueueFull as QueueFull
from .streams import StreamReader as _StreamReader
from .streams import StreamWriter as _StreamWriter
from .streams import _ClientConnectedCallback

_T = _TypeVar("_T")

async def sleep(t: float, /) -> None: ...
async def sleep_ms(t: int, /) -> None: ...
def create_task(coro: _CoroutineLike[_T], /) -> _Task[_T]: ...
def run(coro: _CoroutineLike[_T], /) -> _T: ...
async def wait_for(
    aw: _Awaitable[_T] | _Generator[_Any, None, _T],
    /,
    timeout: float | None,
    sleep: _Callable[[float], _Awaitable[None] | _Generator[None, None, None]] = ...,
) -> _T: ...
async def wait_for_ms(aw: _Awaitable[_T] | _Generator[_Any, None, _T], /, timeout: int) -> _T: ...
async def open_connection(
    host: str | None, port: int | str | None, ssl: bool | _SSLContext | None = None, server_hostname: str | None = None
) -> tuple[_StreamReader, _StreamWriter]: ...
async def start_server(
    cb: _ClientConnectedCallback, /, host: str | None, port: int | str | None, backlog: int = 5, ssl: _SSLContext | None = None
) -> _Server: ...

class ThreadSafeFlag:
    """
    class ThreadSafeFlag
    --------------------
    """

    state: int
    def __init__(self, /) -> None:
        """
        Create a new flag which can be used to synchronise a task with code running
        outside the asyncio loop, such as other threads, IRQs, or scheduler
        callbacks.  Flags start in the cleared state.
        """

    def ioctl(self, req, flags, /): ...
    def set(self, /) -> None:
        """
        Set the flag.  If there is a task waiting on the flag, it will be scheduled
        to run.
        """
        ...

    def clear(self, /) -> None:
        """
        Clear the flag. This may be used to ensure that a possibly previously-set
        flag is clear before waiting for it.
        """
        ...

    async def wait(self, /) -> None:
        """
        Wait for the flag to be set.  If the flag is already set then it returns
        immediately.  The flag is automatically reset upon return from ``wait``.

        A flag may only be waited on by a single task at a time.

        This is a coroutine.
        """
        ...
