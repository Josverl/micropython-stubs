"""
Module: 'quopri' from micropython-lib

location: python-stdlib/quopri/quopri.py
"""

__all__ = ["encode", "encodestring", "decode", "decodestring"]

def encode(input, output, quotetabs, header: bool = False) -> None:
    """Read 'input', apply quoted-printable encoding, and write to 'output'.

    'input' and 'output' are files with readline() and write() methods.
    The 'quotetabs' flag indicates whether embedded tabs and spaces should be
    quoted.  Note that line-ending tabs and spaces are always encoded, as per
    RFC 1521.
    The 'header' flag indicates whether we are encoding spaces as _ as per
    RFC 1522.
    """

def encodestring(s, quotetabs: bool = False, header: bool = False): ...
def decode(input, output, header: bool = False) -> None:
    """Read 'input', apply quoted-printable decoding, and write to 'output'.
    'input' and 'output' are files with readline() and write() methods.
    If 'header' is true, decode underscore as space (per RFC 1522)."""

def decodestring(s, header: bool = False): ...
