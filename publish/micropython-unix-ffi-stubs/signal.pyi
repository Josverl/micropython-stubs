"""
Module: 'signal' from micropython-lib

location: unix-ffi/signal/signal.py
"""

from _typeshed import Incomplete

SIG_DFL: int
SIG_IGN: int
SIGINT: int
SIGPIPE: int
SIGALRM: int
SIGTERM: int
libc: Incomplete
signal_i: Incomplete
signal_p: Incomplete
alarm: Incomplete
pause: Incomplete

def signal(n, handler): ...
