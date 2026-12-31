"""
PIO program loaded at a fixed origin, as needed for a jump table.

ref: https://github.com/micropython/micropython/pull/19618
"""

import rp2
from machine import Pin

# -----------------------------------------------
# add type hints for the rp2.PIO Instructions
try:
    from typing_extensions import TYPE_CHECKING
except ImportError:
    TYPE_CHECKING = False
if TYPE_CHECKING:
    from rp2.asm_pio import *
# -----------------------------------------------


@rp2.asm_pio(origin=0, in_shiftdir=rp2.PIO.SHIFT_LEFT, out_shiftdir=rp2.PIO.SHIFT_RIGHT)  # stubs-ignore: version<1.29.0
def jump_table():
    # the 2 input pins are used as an offset into this table
    jmp("sample")
    jmp("decrement")
    jmp("increment")
    jmp("sample")

    label("decrement")
    jmp(y_dec, "sample")

    label("increment")
    mov(y, invert(y))
    jmp(y_dec, "increment_cont")
    label("increment_cont")
    mov(y, invert(y))

    wrap_target()
    label("sample")
    mov(isr, y)
    push(noblock)
    out(isr, 30)
    in_(pins, 2)
    mov(pc, isr)
    wrap()


sm = rp2.StateMachine(0, jump_table, freq=2_000, in_base=Pin(16))
sm.active(1)

# the default origin allows the program to be loaded at any free offset
rp2.asm_pio(origin=-1)

# origin must be an int
rp2.asm_pio(origin="0")  # type: ignore
