"""
Mathematical functions for complex numbers.

MicroPython module: https://docs.micropython.org/en/v1.30.0/library/cmath.html

CPython module: :mod:`python:cmath` https://docs.python.org/3/library/cmath.html .

The ``cmath`` module provides some basic mathematical functions for
working with complex numbers.

Availability: not available on WiPy and ESP8266. Floating point support
required for this module.

---
Module: 'cmath' on micropython-v1.30.0-esp32-ESP32_GENERIC_S2
"""

# MCU: {'variant': '', 'build': '', 'arch': 'xtensawin', 'port': 'esp32', 'board': 'ESP32_GENERIC_S2', 'board_id': 'ESP32_GENERIC_S2', 'mpy': 'v6.3', 'ver': '1.30.0', 'family': 'micropython', 'cpu': 'ESP32-S2', 'version': '1.30.0'}
# Stubber: v1.30.2
from __future__ import annotations

from typing import SupportsComplex, SupportsFloat, SupportsIndex

from _typeshed import Incomplete
from typing_extensions import Awaitable, TypeAlias, TypeVar

_C: TypeAlias = SupportsFloat | SupportsComplex | SupportsIndex | complex

e: float = 2.7182818
"""base of the natural logarithm"""
pi: float = 3.1415928
"""the ratio of a circle's circumference to its diameter"""

# inspect: arity=1
def polar(z: _C, /) -> tuple[float, float]:
    """
    Returns, as a tuple, the polar form of ``z``.
    """
    ...

# inspect: arity=1
def sqrt(z: _C, /) -> complex:
    """
    Return the square-root of ``z``.
    """
    ...

# inspect: arity=2
def rect(r: float, phi: float, /) -> complex:
    """
    Returns the complex number with modulus ``r`` and phase ``phi``.
    """
    ...

# inspect: arity=1
def sin(z: _C, /) -> complex:
    """
    Return the sine of ``z``.
    """
    ...

# inspect: arity=1
def exp(z: _C, /) -> complex:
    """
    Return the exponential of ``z``.
    """
    ...

# inspect: arity=1
def cos(z: _C, /) -> complex:
    """
    Return the cosine of ``z``.
    """
    ...

# inspect: arity=1
def phase(z: _C, /) -> float:
    """
    Returns the phase of the number ``z``, in the range (-pi, +pi].
    """
    ...

# inspect: arity=1
def log(z: _C, /) -> complex:
    """
    Return the natural logarithm of ``z``.  The branch cut is along the negative real axis.
    """
    ...

# inspect: arity=1
def log10(z: _C, /) -> complex:
    """
    Return the base-10 logarithm of ``z``.  The branch cut is along the negative real axis.
    """
    ...
