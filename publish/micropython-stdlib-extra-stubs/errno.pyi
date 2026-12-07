"""
System error codes.

MicroPython module: https://docs.micropython.org/en/v1.24.0/library/errno.html

CPython module: :mod:`python:errno` https://docs.python.org/3/library/errno.html .

This module provides access to symbolic error codes for `OSError` exception.
A particular inventory of codes depends on :term:`MicroPython port`.

Error codes, based on ANSI C/POSIX standard. All error codes start with
"E". As mentioned above, inventory of the codes depends on
:term:`MicroPython port`. Errors are usually accessible as ``exc.errno``
where ``exc`` is an instance of `OSError`. Usage example::

try:
os.mkdir("my_dir")
except OSError as exc:
if exc.errno == errno.EEXIST:
print("Directory already exists")

---
Module: 'errno' from micropython-lib

location: python-stdlib/errno/errno.py
"""

from __future__ import annotations

from typing import Dict, Final

EPERM: int
"""Operation not permitted"""
ENOENT: int
"""No such file or directory"""
ESRCH: int
EINTR: int
EIO: int
"""I/O error"""
ENXIO: int
E2BIG: int
ENOEXEC: int
EBADF: int
"""Bad file descriptor"""
ECHILD: int
EAGAIN: int
"""Resource temporarily unavailable"""
ENOMEM: int
"""Out of memory"""
EACCES: int
"""Permission denied"""
EFAULT: int
ENOTBLK: int
EBUSY: int
EEXIST: int
"""File exists"""
EXDEV: int
ENODEV: int
"""No such device"""
ENOTDIR: int
EISDIR: int
"""Is a directory"""
EINVAL: int
"""Invalid argument"""
ENFILE: int
EMFILE: int
ENOTTY: int
ETXTBSY: int
EFBIG: int
ENOSPC: int
ESPIPE: int
EROFS: int
EMLINK: int
EPIPE: int
EDOM: int
ERANGE: int
EAFNOSUPPORT: int
ECONNRESET: int
"""Connection reset by peer"""
ENOTCONN: int
"""Transport endpoint is not connected"""
ETIMEDOUT: int
"""Connection timed out"""
EINPROGRESS: int
"""Operation now in progress"""
EOPNOTSUPP: Final[int] = 95
"""Operation not supported"""
EADDRINUSE: Final[int] = 98
"""Address already in use"""
ECONNABORTED: Final[int] = 103
"""Connection aborted"""
ENOBUFS: Final[int] = 105
"""No buffer space available"""
ECONNREFUSED: Final[int] = 111
"""Connection refused"""
EHOSTUNREACH: Final[int] = 113
"""Host is unreachable"""
EALREADY: Final[int] = 114
"""Operation already in progress"""
ENOTSUP: Final[int] = ...
"""Operation not supported"""
