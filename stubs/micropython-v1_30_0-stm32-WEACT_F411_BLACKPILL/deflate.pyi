"""
Module: 'deflate' on micropython-v1.30.0-stm32-WEACT_F411_BLACKPILL-V31_FLASH_8M
"""

# MCU: {'variant': 'V31_FLASH_8M', 'build': '', 'arch': 'armv7emsp', 'port': 'stm32', 'board': 'WEACT_F411_BLACKPILL', 'board_id': 'WEACT_F411_BLACKPILL-V31_FLASH_8M', 'mpy': 'v6.3', 'ver': '1.30.0', 'family': 'micropython', 'cpu': 'STM32F411CE', 'version': '1.30.0'}
# Stubber: v1.30.2
from __future__ import annotations

from typing import Final

from _typeshed import Incomplete

GZIP: Final[int] = 3
RAW: Final[int] = 1
ZLIB: Final[int] = 2
AUTO: Final[int] = 0

class DeflateIO:
    def readline(self, *args, **kwargs) -> Incomplete: ...
    def readinto(self, *args, **kwargs) -> Incomplete: ...
    def read(self, *args, **kwargs) -> Incomplete: ...
    def close(self, *args, **kwargs) -> Incomplete: ...
    def __init__(self, *args, **kwargs) -> None: ...
