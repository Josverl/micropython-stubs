"""
Module: 'usb.device.mouse' from micropython-lib

location: micropython/usb/usb-device-mouse/usb/device/mouse.py
"""

from _typeshed import Incomplete
from micropython import const as const

from usb.device.hid import HIDInterface as HIDInterface

_INTERFACE_PROTOCOL_MOUSE: int

class MouseInterface(HIDInterface):
    _l: bool
    _m: bool
    _r: bool
    _buf: Incomplete
    def __init__(self, interface_str: str = "MicroPython Mouse") -> None: ...
    def send_report(self, dx: int = 0, dy: int = 0): ...
    def click_left(self, down: bool = True): ...
    def click_middle(self, down: bool = True): ...
    def click_right(self, down: bool = True): ...
    def move_by(self, dx, dy): ...

_MOUSE_REPORT_DESC: bytes
