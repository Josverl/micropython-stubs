"""
Module: 'hashlib._sha224' from micropython-lib

location: python-stdlib/hashlib-sha224/hashlib/_sha224.py
"""

from _typeshed import Incomplete

from ._sha256 import sha256 as sha256

class sha224(sha256):
    digest_size: int
    digestsize: int
    _iv: Incomplete
