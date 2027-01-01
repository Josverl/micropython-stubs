"""
Module: 'uasyncio.event' on micropython-v1.30.0-esp32-ESP32_GENERIC_S2
"""

# MCU: {'variant': '', 'build': '', 'arch': 'xtensawin', 'port': 'esp32', 'board': 'ESP32_GENERIC_S2', 'board_id': 'ESP32_GENERIC_S2', 'mpy': 'v6.3', 'ver': '1.30.0', 'family': 'micropython', 'cpu': 'ESP32-S2', 'version': '1.30.0'}
# Stubber: v1.30.2
from __future__ import annotations

from _typeshed import Incomplete

class ThreadSafeFlag:
    # inspect: arity=1
    def set(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=3
    def ioctl(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=1
    def clear(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=1
    async def wait(self, *args, **kwargs) -> Incomplete: ...
    def __init__(self, *args, **kwargs) -> None: ...

class Event:
    # inspect: arity=1
    def set(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=1
    def is_set(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=1
    def clear(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=1
    async def wait(self, *args, **kwargs) -> Incomplete: ...
    def __init__(self, *args, **kwargs) -> None: ...
