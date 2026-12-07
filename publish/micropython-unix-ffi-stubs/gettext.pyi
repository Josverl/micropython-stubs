"""
Module: 'gettext' from micropython-lib

location: unix-ffi/gettext/gettext.py
"""

from _typeshed import Incomplete

libc: Incomplete
gettext_: Incomplete
ngettext_: Incomplete

def gettext(message): ...
def ngettext(singular, plural, n): ...
