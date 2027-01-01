"""
Module: 'umqtt.robust' on micropython-v1.30.0-esp32-ESP32_GENERIC_S2
"""

# MCU: {'variant': '', 'build': '', 'arch': 'xtensawin', 'port': 'esp32', 'board': 'ESP32_GENERIC_S2', 'board_id': 'ESP32_GENERIC_S2', 'mpy': 'v6.3', 'ver': '1.30.0', 'family': 'micropython', 'cpu': 'ESP32-S2', 'version': '1.30.0'}
# Stubber: v1.30.2
from __future__ import annotations

from typing import Final

from _typeshed import Incomplete

class MQTTClient:
    DEBUG: Final[bool] = False
    DELAY: Final[int] = 2
    # inspect: arity=1
    def ping(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=2
    def delay(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=2
    def unsubscribe(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=2
    def set_callback(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=3
    def subscribe(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=1
    def reconnect(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=5
    def set_last_will(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=1
    def disconnect(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=6
    def _send_subunsub(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=3
    def connect(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=2
    def _send_str(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=3
    def log(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=1
    def _recv_len(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=1
    def wait_msg(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=5
    def publish(self, *args, **kwargs) -> Incomplete: ...

    # inspect: arity=2
    def check_msg(self, *args, **kwargs) -> Incomplete: ...
    def __init__(self, *args, **kwargs) -> None: ...
