"""
Module: 'onewire' from micropython-lib

location: micropython/drivers/bus/onewire/onewire.py
"""

from typing import List

from _mpy_shed import AnyReadableBuf, AnyWritableBuf
from _typeshed import Incomplete
from machine import Pin

class OneWireError(Exception): ...

class OneWire:
    SEARCH_ROM: int
    MATCH_ROM: int
    SKIP_ROM: int
    pin: Incomplete
    def __init__(self, pin) -> None:
        """
        The OneWire driver is implemented in software and works on all pins.
        The 1-wire bus is a serial bus that uses just a single wire for communication
        (in addition to wires for ground and power).
        Be sure to put a 4.7k pull-up resistor on the data line.
        """
        ...
    def reset(self, required: bool = False) -> bool:
        """Reset the bus."""
        ...
    def readbit(self) -> int:
        """Read a bit from the bus."""
        ...
    def readbyte(self) -> int:
        """Read a byte from the bus."""
        ...
    def readinto(self, buf) -> None: ...
    def writebit(self, value) -> None:
        """Write a bit on the bus."""
        ...
    def writebyte(self, value) -> None:
        """Write a byte on the bus."""
        ...
    def write(self, buf) -> None:
        """Write a buffer on the bus."""
        ...
    def select_rom(self, rom) -> None:
        """ "Select a specific device by its ROM code."""
        ...
    def scan(self) -> List[bytearray]:
        """Return a list of devices on the bus."""
        ...
    def _search_rom(self, l_rom, diff) -> tuple[bytearray | None, int]: ...
    def crc8(self, data) -> int: ...
