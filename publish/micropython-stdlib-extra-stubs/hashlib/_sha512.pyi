"""
Module: 'hashlib._sha512' from micropython-lib

location: python-stdlib/hashlib-sha512/hashlib/_sha512.py
"""

from _typeshed import Incomplete

from ._sha import sha as sha

_SHA_BLOCKSIZE: int
ROR64: Incomplete
Ch: Incomplete
Maj: Incomplete
S: Incomplete
R: Incomplete
Sigma0: Incomplete
Sigma1: Incomplete
Gamma0: Incomplete
Gamma1: Incomplete

class sha512(sha):
    digest_size: int
    digestsize: int
    block_size = _SHA_BLOCKSIZE
    _iv: Incomplete
    def _transform(self): ...
    _count_lo: Incomplete
    _local: int
    _data: Incomplete
    def _update(self, buffer) -> None: ...
    def _final(self): ...
