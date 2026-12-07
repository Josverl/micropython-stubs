"""
Module: 'pprint' from micropython-lib

location: python-stdlib/pprint/pprint.py
"""

from _typeshed import Incomplete
from micropython import const as const

_NONCONTAINER: int
_SIMPLE: int
_LIST: int
_SET: int
_TUPLE: int
_DICT: int

class PrettyPrinter:
    """A convenience class for storing pretty printer settings.

    Wraps around pformat() and pprint() calls, saving the settings for each
    call.  For parameter descriptions, look at pprint() documentation.
    """

    _indent: Incomplete
    _depth: Incomplete
    _stream: Incomplete
    _sort_dicts: Incomplete
    def __init__(self, indent: int = 1, depth: int = 1, stream=None, sort_dicts: bool = True) -> None: ...
    def pformat(self, obj):
        """Call pformat() function with cached constructor values"""
    def pprint(self, obj) -> None:
        """Call pprint() function with cached constructor values"""

def pformat(obj, indent: int = 1, depth: int = 1, sort_dicts: bool = True):
    """Simply calls pprint() but capturing prints into a string and returning.

    Does not add a newline to the end like pprint() does.
    """

def pp(obj, *args, sort_dicts: bool = False, **kwargs) -> None:
    """Same as pprint() except the default value of sort_dicts is False"""

def pprint(obj, stream=None, indent: int = 1, depth: int = 1, sort_dicts: bool = True) -> None:
    """Simple implementation of a pretty-printer.

    It does not produce the same output as the CPython implementation, but it\'s
    close.  Instead, it is intended to simply expand lists and dictionaries to
    multiple lines for easy viewing.  When the recursion depth has been
    reached, the elements will be printed with repl(item) instead of the
    CPython implementation of eliding the results (e.g., "{...}").  This is
    because this implementation is not as safe as the CPython implementation
    for deep recursion, which is detailed two paragraphs lower.

    Only expands containers.  Currently supported containers are set, list,
    dict, and tuple.

    The depth parameter defaults to 1 which is different from the CPython
    implementation which defaults to None, meaning infinite recursion.  This
    implementation is significantly simpler and does not have safety checks
    against recursive structures (i.e., structures that contain a copy of
    themselves somewhere) or costly overexpansion.  This simplicity gains speed
    and memory efficiency at the potential cost of expanding too far.  Increase
    the depth parameter cautiously.

    stream
        The desired output stream.  If omitted (or False), the standard output
        stream will be used.

    indent
        Number of space to indent for each level of nesting.

    depth
        The maximum depth to print out nested structures.  Set to None for
        infinite depth.  Warning: be careful of infinite depth as infinite
        recursion and overexpansion checks are not performed.

    sort_dicts
        If true, dict keys are sorted.  You must ensure that the dicts
        encountered can be sorted against each other (for example, int cannot
        compare against a tuple, both of which can be dict keys).

    Note: raises TypeError if sort_dicts is on and sorting finds a type
    mismatch
    """

def ppdir(obj, *args, hidden: bool = False, **kwargs) -> None:
    """Like calling pprint(dir(obj))

    This method is for listing the available attributes and methods of an
    object.  The main difference is that you can hide elements that start with
    an underscore by specifying hidden=False, which is the default.

    Additional arguments are forwarded on to pprint().
    """

def _pprint_impl(obj, stream, indent, sort_dicts, maxlevel, level, indent_per_level) -> None: ...
def _container_type(obj): ...
def _pprint_simple_container(obj, type_code, stream, indent, sort_dicts, maxlevel, level, indent_per_level) -> None: ...
def _pprint_dict(obj, type_code, stream, indent, sort_dicts, maxlevel, level, indent_per_level): ...
