"""
Module: 'usb.device.hid' from micropython-lib

location: micropython/usb/usb-device-hid/usb/device/hid.py
"""

from _typeshed import Incomplete
from micropython import const as const

from .core import Descriptor as Descriptor
from .core import Interface as Interface
from .core import split_bmRequestType as split_bmRequestType

_EP_IN_FLAG: Incomplete
_STAGE_IDLE: int
_STAGE_SETUP: int
_STAGE_DATA: int
_STAGE_ACK: int
_REQ_TYPE_STANDARD: int
_REQ_TYPE_CLASS: int
_REQ_TYPE_VENDOR: int
_REQ_TYPE_RESERVED: int
_DESC_HID_TYPE: int
_DESC_REPORT_TYPE: int
_DESC_PHYSICAL_TYPE: int
_INTERFACE_CLASS: int
_INTERFACE_SUBCLASS_NONE: int
_INTERFACE_SUBCLASS_BOOT: int
_INTERFACE_PROTOCOL_NONE: int
_INTERFACE_PROTOCOL_KEYBOARD: int
_INTERFACE_PROTOCOL_MOUSE: int
_REQ_CONTROL_GET_REPORT: int
_REQ_CONTROL_GET_IDLE: int
_REQ_CONTROL_GET_PROTOCOL: int
_REQ_CONTROL_GET_DESCRIPTOR: int
_REQ_CONTROL_SET_REPORT: int
_REQ_CONTROL_SET_IDLE: int
_REQ_CONTROL_SET_PROTOCOL: int
_STD_DESC_INTERFACE_LEN: int
_STD_DESC_ENDPOINT_LEN: int

class HIDInterface(Interface):
    report_descriptor: Incomplete
    extra_descriptors: Incomplete
    _set_report_buf: Incomplete
    protocol: Incomplete
    interface_str: Incomplete
    interval_ms: Incomplete
    _int_ep: Incomplete
    def __init__(
        self, report_descriptor, extra_descriptors=[], set_report_buf=None, protocol=..., interface_str=None, interval_ms: int = 8
    ) -> None: ...
    def get_report(self): ...
    def on_set_report(self, report_data, report_id, report_type): ...
    def busy(self): ...
    def send_report(self, report_data, timeout_ms: int = 100): ...
    idle_rate: int
    def desc_cfg(self, desc, itf_num, ep_num, strs) -> None: ...
    def num_eps(self): ...
    def get_hid_descriptor(self, desc=None): ...
    def on_interface_control_xfer(self, stage, request): ...
