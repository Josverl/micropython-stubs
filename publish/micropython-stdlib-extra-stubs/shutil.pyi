"""
Module: 'shutil' from micropython-lib

location: python-stdlib/shutil/shutil.py
"""

from typing import NamedTuple

from _typeshed import Incomplete

class _ntuple_diskusage(NamedTuple):
    total: Incomplete
    used: Incomplete
    free: Incomplete

def rmtree(d) -> None: ...
def copyfileobj(src, dest, length: int = 512) -> None: ...
def disk_usage(path): ...
