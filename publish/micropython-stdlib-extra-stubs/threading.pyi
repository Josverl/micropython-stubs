"""
Module: 'threading' from micropython-lib

location: python-stdlib/threading/threading.py
"""

from _typeshed import Incomplete

class Thread:
    target: Incomplete
    args: Incomplete
    kwargs: Incomplete
    def __init__(self, group=None, target=None, name=None, args=(), kwargs=None) -> None: ...
    def start(self) -> None: ...
    def run(self) -> None: ...
