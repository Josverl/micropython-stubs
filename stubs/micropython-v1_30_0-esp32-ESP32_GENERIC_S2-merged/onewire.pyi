"""
Module: 'onewire' on micropython-v1.30.0-esp32-ESP32_GENERIC_S2
"""

# MCU: {'variant': '', 'build': '', 'arch': 'xtensawin', 'port': 'esp32', 'board': 'ESP32_GENERIC_S2', 'board_id': 'ESP32_GENERIC_S2', 'mpy': 'v6.3', 'ver': '1.30.0', 'family': 'micropython', 'cpu': 'ESP32-S2', 'version': '1.30.0'}
# Stubber: v1.30.2
from __future__ import annotations

from typing import Final

from _typeshed import Incomplete

class OneWireError(Exception): ...

class OneWire:
    SKIP_ROM: Final[int] = 204
    SEARCH_ROM: Final[int] = 240
    MATCH_ROM: Final[int] = 85
    # inspect: arity=2
    def select_rom(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=2
    def writebit(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=2
    def writebyte(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=3
    def _search_rom(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=2
    def write(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=2
    def crc8(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=2
    def readinto(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=1
    def scan(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=2
    def reset(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=1
    def readbit(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=1
    def readbyte(self, *args, **kwargs) -> Incomplete: ...
    def __init__(self, *args, **kwargs) -> None: ...
