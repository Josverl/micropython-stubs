"""
Module: 'urequests' on micropython-v1.30.0-esp32-ESP32_GENERIC_S2
"""

# MCU: {'variant': '', 'build': '', 'arch': 'xtensawin', 'port': 'esp32', 'board': 'ESP32_GENERIC_S2', 'board_id': 'ESP32_GENERIC_S2', 'mpy': 'v6.3', 'ver': '1.30.0', 'family': 'micropython', 'cpu': 'ESP32-S2', 'version': '1.30.0'}
# Stubber: v1.30.2
from __future__ import annotations

from typing import Any, AsyncGenerator, Final, Generator

from _typeshed import Incomplete

# inspect: arity=1
def head(*args, **kwargs) -> Incomplete: ...

# inspect: arity=1
def delete(*args, **kwargs) -> Incomplete: ...

# inspect: arity=6
def request(*args, **kwargs) -> Incomplete: ...

# inspect: arity=1
def patch(*args, **kwargs) -> Incomplete: ...

# inspect: arity=1
def post(*args, **kwargs) -> Incomplete: ...

# inspect: arity=1
def put(*args, **kwargs) -> Incomplete: ...

# inspect: arity=1
def get(*args, **kwargs) -> Incomplete: ...

class Response:
    # inspect: arity=1
    def json(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=1
    def close(self, *args, **kwargs) -> Incomplete: ...

    content: Incomplete  ## <class 'property'> = <property>
    text: Incomplete  ## <class 'property'> = <property>
    def __init__(self, *args, **kwargs) -> None: ...

class BodyStream:
    # inspect: arity=2
    def read(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=2
    def readinto(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=1
    def close(self, *args, **kwargs) -> Incomplete: ...
    def __init__(self, *args, **kwargs) -> None: ...
