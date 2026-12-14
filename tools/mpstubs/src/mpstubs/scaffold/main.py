# Basic blinky
import time

from machine import Pin

# Adjust the pin number according to your board
led = Pin(25, Pin.OUT, value=1)

while True:
    print("LED:", led())
    time.sleep_ms(500)
    led(not led())
