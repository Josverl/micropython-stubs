"""
Module: 'usb.core' from micropython-lib

location: unix-ffi/pyusb/usb/core.py
"""

from _typeshed import Incomplete

UINTPTR_SIZE: int
UINTPTR: Incomplete

def _align_word(x): ...

ptr_descriptor: Incomplete
libusb_device_descriptor: Incomplete
libusb_config_descriptor: Incomplete
libusb_interface: Incomplete
libusb_interface_descriptor: Incomplete
libusb: Incomplete
libusb_init: Incomplete
libusb_exit: Incomplete
libusb_get_device_list: Incomplete
libusb_free_device_list: Incomplete
libusb_get_device_descriptor: Incomplete
libusb_get_config_descriptor: Incomplete
libusb_free_config_descriptor: Incomplete
libusb_open: Incomplete
libusb_set_configuration: Incomplete
libusb_claim_interface: Incomplete
libusb_control_transfer: Incomplete

def _new(sdesc): ...

class Interface:
    bInterfaceClass: Incomplete
    bInterfaceSubClass: Incomplete
    iInterface: Incomplete
    extra_descriptors: Incomplete
    def __init__(self, descr) -> None: ...

class Configuration:
    _itfs: Incomplete
    bNumInterfaces: Incomplete
    bConfigurationValue: Incomplete
    bmAttributes: Incomplete
    bMaxPower: Incomplete
    extra_descriptors: Incomplete
    def __init__(self, dev, cfg_idx) -> None: ...
    def __iter__(self): ...

class Device:
    _TIMEOUT_DEFAULT: int
    _dev: Incomplete
    _num_cfg: Incomplete
    _handle: Incomplete
    _claim_itf: Incomplete
    idVendor: Incomplete
    idProduct: Incomplete
    def __init__(self, dev, descr) -> None: ...
    def __iter__(self): ...
    def __getitem__(self, i): ...
    def _open(self) -> None: ...
    def _claim_interface(self, i) -> None: ...
    def set_configuration(self) -> None: ...
    def ctrl_transfer(self, bmRequestType, bRequest, wValue: int = 0, wIndex: int = 0, data_or_wLength=None, timeout=None): ...

def find(*, find_all: bool = False, custom_match=None, idVendor=None, idProduct=None): ...
