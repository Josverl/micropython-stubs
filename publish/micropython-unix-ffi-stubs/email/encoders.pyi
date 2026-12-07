"""
Module: 'email.encoders' from micropython-lib

location: unix-ffi/email.encoders/email/encoders.py
"""

__all__ = ["encode_base64", "encode_quopri", "encode_7or8bit", "encode_noop"]

def encode_base64(msg) -> None:
    """Encode the message's payload in Base64.

    Also, add an appropriate Content-Transfer-Encoding header.
    """

def encode_quopri(msg) -> None:
    """Encode the message's payload in quoted-printable.

    Also, add an appropriate Content-Transfer-Encoding header.
    """

def encode_7or8bit(msg) -> None:
    """Set the Content-Transfer-Encoding header to 7bit or 8bit."""

def encode_noop(msg) -> None:
    """Do nothing."""
