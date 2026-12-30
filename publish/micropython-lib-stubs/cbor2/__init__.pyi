"""
Module: 'cbor2' from micropython-lib

location: python-ecosys/cbor2/cbor2/__init__.py
"""

from ._decoder import CBORDecoder as CBORDecoder, load as load, loads as loads
from ._encoder import CBOREncoder as CBOREncoder, dump as dump, dumps as dumps
