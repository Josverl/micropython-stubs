"""
Module: 'hashlib._sha' from micropython-lib

location: python-stdlib/hashlib-core/hashlib/_sha.py
"""

from _typeshed import Incomplete

class sha:
    _digest: Incomplete
    _count_lo: int
    _count_hi: int
    _data: Incomplete
    _local: int
    _digestsize: Incomplete
    def __init__(self, s=None) -> None: ...
    def update(self, s) -> None: ...
    def digest(self): ...
    def hexdigest(self): ...
    def copy(self): ...
