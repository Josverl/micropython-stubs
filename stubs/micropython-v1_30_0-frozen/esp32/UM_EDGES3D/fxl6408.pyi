# Micropython v1.30.0 frozen stubs
from _typeshed import Incomplete
from machine import I2C as I2C
from micropython import const as const

_FXL6408_ADDRESS: int
_DEVICE_ID_REGISTER: int
_IO_DIRECTION_REGISTER: int
_OUTPUT_STATE_REGISTER: int
_OUTPUT_HIGH_Z_REGISTER: int
_INPUT_DEFAULT_STATE_REGISTER: int
_PULL_ENABLE_REGISTER: int
_PULL_SELECT_REGISTER: int
_INPUT_STATUS_REGISTER: int
_INTERRUPT_MASK_REGISTER: int
_INTERRUPT_STATUS_REGISTER: int
_MANUFACTURER_ID: int
_SW_RESET: int

class FXL6408:
    IN: int
    OUT: int
    PULL_DOWN: int
    PULL_UP: int
    i2c: Incomplete
    address: Incomplete
    def __init__(self, i2c, address=...) -> None: ...
    def _read_register(self, register): ...
    def _write_register(self, register, value) -> None: ...
    def _write_bit(self, register, pin, state) -> None: ...
    @property
    def device_id(self):
        """The device ID and control register."""
    def config(self, pin, mode, pull=None, value=None) -> None:
        """
        Configure an expander pin (0-7) as FXL6408.IN or FXL6408.OUT.
        pull can be None, FXL6408.PULL_UP or FXL6408.PULL_DOWN.
        For outputs, value sets the initial level before the pin is driven.
        """
    def value(self, pin, state=None):
        """Read an expander pin, or set its output level if state is given."""
    def reset(self) -> None:
        """Software reset the chip back to its power-on defaults."""
