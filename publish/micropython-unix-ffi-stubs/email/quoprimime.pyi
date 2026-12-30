"""
Module: 'email.quoprimime' from micropython-lib

location: unix-ffi/email.encoders/email/quoprimime.py
"""

import io

from _typeshed import Incomplete

__all__ = [
    "header_length",
    "body_length",
    "unquote",
    "quote",
    "header_encode",
    "body_encode",
    "decode",
    "body_decode",
    "decodestring",
    "header_decode",
]

def header_length(bytearray):
    """Return a header quoted-printable encoding length.

    Note that this does not include any RFC 2047 chrome added by
    `header_encode()`.

    :param bytearray: An array of bytes (a.k.a. octets).
    :return: The length in bytes of the byte array when it is encoded with
        quoted-printable for headers.
    """

def body_length(bytearray):
    """Return a body quoted-printable encoding length.

    :param bytearray: An array of bytes (a.k.a. octets).
    :return: The length in bytes of the byte array when it is encoded with
        quoted-printable for bodies.
    """

def unquote(s):
    """Turn a string in the form =AB to the ASCII character with value 0xab"""

def quote(c): ...
def header_encode(header_bytes, charset: str = "iso-8859-1"):
    """Encode a single header line with quoted-printable (like) encoding.

    Defined in RFC 2045, this `Q' encoding is similar to quoted-printable, but
    used specifically for email header fields to allow charsets with mostly 7
    bit characters (and some 8 bit) to remain more or less readable in non-RFC
    2045 aware mail clients.

    charset names the character set to use in the RFC 2046 header.  It
    defaults to iso-8859-1.
    """

class _body_accumulator(io.StringIO):
    eol: Incomplete
    maxlinelen: Incomplete
    def __init__(self, maxlinelen, eol, *args, **kw) -> None: ...
    def write_str(self, s) -> None:
        """Add string s to the accumulated body."""
    room: Incomplete
    def newline(self) -> None:
        """Write eol, then start new line."""
    def write_soft_break(self) -> None:
        """Write a soft break, then start a new line."""
    def write_wrapped(self, s, extra_room: int = 0) -> None:
        """Add a soft line break if needed, then write s."""
    def write_char(self, c, is_last_char) -> None: ...

def body_encode(body, maxlinelen: int = 76, eol=...):
    """Encode with quoted-printable, wrapping at maxlinelen characters.

    Each line of encoded text will end with eol, which defaults to "\\n".  Set
    this to "\\r\\n" if you will be using the result of this function directly
    in an email.

    Each line will be wrapped at, at most, maxlinelen characters before the
    eol string (maxlinelen defaults to 76 characters, the maximum value
    permitted by RFC 2045).  Long lines will have the \'soft line break\'
    quoted-printable character "=" appended to them, so the decoded text will
    be identical to the original text.

    The minimum maxlinelen is 4 to have room for a quoted character ("=XX")
    followed by a soft line break.  Smaller values will generate a
    ValueError.

    """

def decode(encoded, eol=...):
    """Decode a quoted-printable string.

    Lines are separated with eol, which defaults to \\n.
    """

body_decode = decode
decodestring = decode

def header_decode(s):
    """Decode a string encoded with RFC 2045 MIME header `Q' encoding.

    This function does not parse a full MIME header value encoded with
    quoted-printable (like =?iso-8895-1?q?Hello_World?=) -- please use
    the high level email.header class for that functionality.
    """
