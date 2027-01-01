"""
Module: 'uasyncio.lock' on micropython-v1.30.0-rp2-RPI_PICO2_W
"""

# MCU: {'mpy': 'v6.3', 'build': '', 'ver': '1.30.0', 'arch': 'armv7emsp', 'version': '1.30.0', 'port': 'rp2', 'board': 'RPI_PICO2_W', 'family': 'micropython', 'board_id': 'RPI_PICO2_W', 'variant': '', 'cpu': 'RP2350'}
# Stubber: v1.30.2
from __future__ import annotations

from typing import Generator

from _typeshed import Incomplete

class Lock:
    def locked(self, *args, **kwargs) -> Incomplete: ...
    def release(self, *args, **kwargs) -> Incomplete: ...
    def acquire(self, *args, **kwargs) -> Generator:  ## = <generator>
        ...
    def __init__(self, *args, **kwargs) -> None: ...
