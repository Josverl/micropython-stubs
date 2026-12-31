import asyncio
from typing_extensions import assert_type

# Regression for #931: aioespnow queues I/O through asyncio.core._io_queue.
assert_type(asyncio.core._io_queue, asyncio.core.IOQueue)


async def _queue_read(stream: object):
    asyncio.core._io_queue.queue_read(stream)
    yield


async def _wait_readable(stream: object) -> None:
    # MicroPython's scheduler resumes the coroutine once I/O is ready. Pyright
    # sees `async def` with `yield` as a non-awaitable async generator instead.
    # Keep the exception local so other invalid awaits are still reported.
    await _queue_read(stream)  # pyright: ignore[reportGeneralTypeIssues]
