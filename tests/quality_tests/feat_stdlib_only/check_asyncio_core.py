import asyncio
from typing_extensions import assert_type

# Verify the stdlib overlay exposes the I/O queue without board stubs.
# This does not check how Pyright classifies aioespnow's coroutine body (#931).
assert_type(asyncio.core._io_queue, asyncio.core.IOQueue)
asyncio.core._io_queue.queue_read(object())
