"""Type hints for the ``rp2.asm_pio`` DSL on RP2350.

Released MicroPython exposes the same assembler DSL on RP2040 and RP2350.
Use ``from rp2.asm_pio_rp2350 import *`` in a ``TYPE_CHECKING`` block
instead of importing the baseline separately.
"""

from rp2.asm_pio_rp2040 import *  # noqa: F401,F403
from rp2.asm_pio_rp2040 import _PIOInstr  # re-export the chainable instruction Protocol
