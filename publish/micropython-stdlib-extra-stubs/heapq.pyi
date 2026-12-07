"""
Heap queue algorithm.

MicroPython module: https://docs.micropython.org/en/v1.24.0/library/heapq.html

CPython module: :mod:`python:heapq` https://docs.python.org/3/library/heapq.html .

This module implements the
`min heap queue algorithm <https://en.wikipedia.org/wiki/Heap_%28data_structure%29>`_.

A heap queue is essentially a list that has its elements stored in such a way
that the first item of the list is always the smallest.

---
Module: 'heapq' from micropython-lib

location: python-stdlib/heapq/heapq.py
"""

from __future__ import annotations

from _heapq import *
from collections.abc import Generator
from typing import Any

from _typeshed import Incomplete
from typing_extensions import TypeVar

_T = TypeVar("_T")

__all__ = ["heappush", "heappop", "heapreplace", "heappushpop", "heapify", "nlargest", "nsmallest", "merge"]

def heappush(heap, item) -> None:
    """
    Push the ``item`` onto the ``heap``.
    """

def heappop(heap) -> _T:
    """
    Pop the first item from the ``heap``, and return it.  Raise ``IndexError`` if
    ``heap`` is empty.

    The returned item will be the smallest item in the ``heap``.
    """

def heapreplace(heap, item):
    """Pop and return the current smallest value, and add the new item.

    This is more efficient than heappop() followed by heappush(), and can be
    more appropriate when using a fixed-size heap.  Note that the value
    returned may be larger than item!  That constrains reasonable uses of
    this routine unless written as part of a conditional replacement:

        if item > heap[0]:
            item = heapreplace(heap, item)
    """

def heappushpop(heap, item):
    """Fast version of a heappush followed by a heappop."""

def heapify(x) -> None:
    """
    Convert the list ``x`` into a heap.  This is an in-place operation.
    """

def nlargest(n, iterable):
    """Find the n largest elements in a dataset.

    Equivalent to:  sorted(iterable, reverse=True)[:n]
    """

def nsmallest(n, iterable):
    """Find the n smallest elements in a dataset.

    Equivalent to:  sorted(iterable)[:n]
    """

def merge(*iterables) -> Generator[Incomplete, Incomplete]:
    """Merge multiple sorted inputs into a single sorted output.

    Similar to `sorted(itertools.chain(*iterables))` but returns a generator,
    does not pull the data into memory all at once, and assumes that each of
    the input streams is already sorted (smallest to largest).

    >>> list(merge([1,3,5,7], [0,2,4,8], [5,10,15,20], [], [25]))
    [0, 1, 2, 3, 4, 5, 5, 7, 8, 10, 15, 20, 25]

    """

_nsmallest = nsmallest
_nlargest = nlargest
