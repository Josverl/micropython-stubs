# Micropython v1.30.0 frozen stubs
from _typeshed import Incomplete

ANTENNA_SELECT: int
i2c: Incomplete
max17048: Incomplete
io_expander: Incomplete

def get_bat_voltage():
    """Read the battery voltage from the fuel gauge"""

def get_state_of_charge():
    """Read the battery state of charge from the fuel gauge"""

def get_vbus_present():
    """Detect if VBUS (5V) power source is present"""

def set_pixel_power(state) -> None:
    """Enable or Disable power to the onboard NeoPixel to either show colour, or to reduce power for deep sleep."""

def set_antenna_external(state) -> None:
    """Set the RF switch to the external uFL connector (True) or the onboard antenna (False)."""

def rgb_color_wheel(wheel_pos):
    """Color wheel to allow for cycling through the rainbow of RGB colors."""

def go_deepsleep(t) -> None:
    """Deep sleep helper that also powers down the on-board NeoPixel."""
