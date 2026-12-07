"""
Module: 'mhz19' from micropython-lib

location: micropython/drivers/sensor/mhz19/mhz19.py
"""

from _typeshed import Incomplete

class TimeoutError(Exception): ...

class MHZ19:
    """MH-Z19 CO2 sensor driver"""

    pin: Incomplete
    max_value: Incomplete
    def __init__(self, pin, max_value: int = 5000) -> None:
        """
        Args:
            pin: the pin that the PWM pin on the MH-Z19 is connected to.
            max_value: upper bound of measuring range. usually 2000 or 5000.
        """
    def _wait_on_condition(self, cond, timeout: int = 5000) -> None: ...
    def pwm_read(self):
        """Read CO2 value via PWM pin.

        Reading usually takes 1-2 seconds.

        Returns:
            CO2 value in ppm (parts per million), with an accuracy of
            ±(50 + result * 0.05) ppm.
        Raises:
            TimeoutError: if the reading takes more than 5 seconds.
        """
