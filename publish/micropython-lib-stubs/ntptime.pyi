"""
Module: 'ntptime' from micropython-lib

location: micropython/net/ntptime/ntptime.py
"""

host: str
timeout: int

def time(): ...
def settime() -> None: ...
