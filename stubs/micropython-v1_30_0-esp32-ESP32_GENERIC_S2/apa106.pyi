"""
Module: 'apa106' on micropython-v1.30.0-esp32-ESP32_GENERIC_S2
"""

# MCU: {'variant': '', 'build': '', 'arch': 'xtensawin', 'port': 'esp32', 'board': 'ESP32_GENERIC_S2', 'board_id': 'ESP32_GENERIC_S2', 'mpy': 'v6.3', 'ver': '1.30.0', 'family': 'micropython', 'cpu': 'ESP32-S2', 'version': '1.30.0'}
# Stubber: v1.30.2
from __future__ import annotations

from _typeshed import Incomplete

class NeoPixel:
    ORDER: tuple = ()
    # inspect: arity=1
    def write(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=2
    def fill(self, *args, **kwargs) -> Incomplete: ...
    def __init__(self, *args, **kwargs) -> None: ...

class APA106:
    ORDER: tuple = ()
    # inspect: arity=1
    def write(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=2
    def fill(self, *args, **kwargs) -> Incomplete: ...
    def __init__(self, *args, **kwargs) -> None: ...
