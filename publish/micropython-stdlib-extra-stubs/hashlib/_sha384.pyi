"""
Module: 'hashlib._sha384' from micropython-lib

location: python-stdlib/hashlib-sha384/hashlib/_sha384.py
"""

from _typeshed import Incomplete

from ._sha512 import sha512 as sha512

class sha384(sha512):
    digest_size: int
    digestsize: int
    _iv: Incomplete
