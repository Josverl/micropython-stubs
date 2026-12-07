"""
Wait for events on a set of streams.

MicroPython module: https://docs.micropython.org/en/v1.24.0/library/select.html

CPython module: :mod:`python:select` https://docs.python.org/3/library/select.html .

This module provides functions to efficiently wait for events on multiple
`streams <stream>` (select streams which are ready for operations).

---
Module: 'select' from micropython-lib

location: unix-ffi/select/select.py
"""

from __future__ import annotations

from typing import Any, Iterable, Iterator, List, Optional, Tuple

from _typeshed import Incomplete
from uselect import *

libc: Incomplete
epoll_create: Incomplete
epoll_ctl: Incomplete
epoll_wait: Incomplete
EPOLLIN: int
EPOLLPRI: int
EPOLLOUT: int
EPOLLERR: int
EPOLLHUP: int
EPOLLRDHUP: int
EPOLLONESHOT: Incomplete
EPOLLET: Incomplete
EPOLL_CTL_ADD: int
EPOLL_CTL_DEL: int
EPOLL_CTL_MOD: int
POLLPRI: int
epoll_event: str

class Epoll:
    epfd: Incomplete
    evbuf: Incomplete
    registry: Incomplete
    def __init__(self, epfd) -> None: ...
    def register(self, fd, eventmask=..., retval=None) -> None:
        """retval is extension to stdlib, value to use in results from .poll()."""
    def unregister(self, fd) -> None: ...
    def poll_ms(self, timeout: int = -1): ...
    def poll(self, timeout: int = -1): ...
    def close(self) -> None: ...

def epoll(sizehint: int = 4): ...
