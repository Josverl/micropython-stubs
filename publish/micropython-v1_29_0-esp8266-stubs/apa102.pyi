# Micropython v1.29.0 frozen stubs
from _typeshed import Incomplete
from neopixel import NeoPixel

class APA102(NeoPixel):
    ORDER: tuple = ()
    clock_pin: Incomplete
    def __init__(self, clock_pin, data_pin, n, bpp: int = 4) -> None: ...
    def write(self) -> None: ...

def apa102_write(*args, **kwargs) -> Incomplete: ...
