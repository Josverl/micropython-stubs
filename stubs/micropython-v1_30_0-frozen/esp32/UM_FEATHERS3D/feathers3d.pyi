# Micropython v1.30.0 frozen stubs
from _typeshed import Incomplete

i2c: Incomplete
max17048: Incomplete

def get_bat_voltage():
    """Read the battery voltage from the fuel gauge"""

def get_state_of_charge():
    """Read the battery state of charge from the fuel gauge"""

def get_vbus_present():
    """Detect if VBUS (5V) power source is present"""

def set_ldo2_power(state) -> None:
    """Enable or Disable power to the second LDO"""

def set_antenna_external(state) -> None:
    """Set the RF switch to the external uFL connector (True) or the onboard antenna (False)."""

def led_set(state) -> None:
    """Set the state of the BLUE LED"""

def led_blink() -> None:
    """Toggle the BLUE LED"""

def get_amb_light():
    """Get Ambient Light Sensor reading"""

def rgb_color_wheel(wheel_pos):
    """Color wheel to allow for cycling through the rainbow of RGB colors."""
