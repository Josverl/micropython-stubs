"""
Module: 'hs3003' from micropython-lib

location: micropython/drivers/sensor/hs3003/hs3003.py
"""

from _typeshed import Incomplete

class HS3003:
    bus: Incomplete
    address: Incomplete
    def __init__(self, bus, address: int = 68) -> None: ...
    def _read_data(self): ...
    def humidity(self):
        """Returns the relative humidity in percent."""
    def temperature(self):
        """Returns the temperature in degrees Celsius."""
