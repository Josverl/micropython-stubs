# Micropython v1.30.0 frozen stubs
from _typeshed import Incomplete

i2c: Incomplete
max17048: Incomplete
io_expander: Incomplete

def get_bat_voltage():
    """Read the battery voltage from the fuel gauge"""

def get_state_of_charge():
    """Read the battery state of charge from the fuel gauge"""

def set_antenna_external(state) -> None:
    """Set the RF switch to the external uFL connector (True) or the onboard antenna (False)."""
