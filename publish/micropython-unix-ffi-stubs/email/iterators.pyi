"""
Module: 'email.iterators' from micropython-lib

location: unix-ffi/email.message/email/iterators.py
"""

from collections.abc import Generator

from _typeshed import Incomplete

__all__ = ["walk", "body_line_iterator", "typed_subpart_iterator"]

def walk(self) -> Generator[Incomplete]:
    """Walk over the message tree, yielding each subpart.

    The walk is performed in depth-first order.  This method is a
    generator.
    """

def body_line_iterator(msg, decode: bool = False) -> Generator[Incomplete]:
    """Iterate over the parts, returning string payloads line-by-line.

    Optional decode (default False) is passed through to .get_payload().
    """

def typed_subpart_iterator(msg, maintype: str = "text", subtype=None) -> Generator[Incomplete]:
    """Iterate over the subparts with a given MIME type.

    Use `maintype\' as the main MIME type to match against; this defaults to
    "text".  Optional `subtype\' is the MIME subtype to match against; if
    omitted, only the main type is matched.
    """
