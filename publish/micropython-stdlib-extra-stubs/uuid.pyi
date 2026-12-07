"""
Module: 'uuid' from micropython-lib

location: python-stdlib/uuid/uuid.py
"""

from _typeshed import Incomplete

class UUID:
    bytes: Incomplete
    def __init__(self, bytes) -> None: ...
    @property
    def hex(self): ...
    def __str__(self) -> str: ...
    def __repr__(self) -> str: ...

def uuid4():
    """Generates a random UUID compliant to RFC 4122 pg.14"""
