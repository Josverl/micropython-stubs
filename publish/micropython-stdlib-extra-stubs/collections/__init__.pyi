"""
Collection and container types.

MicroPython module: https://docs.micropython.org/en/v1.24.0/library/collections.html

CPython module: :mod:`python:collections` https://docs.python.org/3/library/collections.html .

This module implements advanced collection and container types to
hold/accumulate various objects.

---
Module: 'collections' from micropython-lib

location: python-stdlib/collections/collections/__init__.py
"""

from __future__ import annotations
from ucollections import *
from .defaultdict import defaultdict as defaultdict
from collections.abc import Iterable, Iterator, MutableSequence
from typing import Any, Dict, Generic, SupportsIndex, TypeVar

_T = TypeVar("_T")
_KT = TypeVar("_KT")
_VT = TypeVar("_VT")

class MutableMapping: ...
