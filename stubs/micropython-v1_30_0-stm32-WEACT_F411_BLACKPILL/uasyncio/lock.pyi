"""
Module: 'uasyncio.lock' on micropython-v1.30.0-stm32-WEACT_F411_BLACKPILL-V31_FLASH_8M
"""

# MCU: {'variant': 'V31_FLASH_8M', 'build': '', 'arch': 'armv7emsp', 'port': 'stm32', 'board': 'WEACT_F411_BLACKPILL', 'board_id': 'WEACT_F411_BLACKPILL-V31_FLASH_8M', 'mpy': 'v6.3', 'ver': '1.30.0', 'family': 'micropython', 'cpu': 'STM32F411CE', 'version': '1.30.0'}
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
