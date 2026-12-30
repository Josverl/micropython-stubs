"""
Module: 'fcntl' from micropython-lib

location: unix-ffi/fcntl/fcntl.py
"""

from _typeshed import Incomplete

libc: Incomplete
fcntl_l: Incomplete
fcntl_s: Incomplete
ioctl_l: Incomplete
ioctl_s: Incomplete

def fcntl(fd, op, arg: int = 0): ...
def ioctl(fd, op, arg: int = 0, mut: bool = False): ...
