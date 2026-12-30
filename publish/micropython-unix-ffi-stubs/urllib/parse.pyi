"""
Module: 'urllib.parse' from micropython-lib

location: unix-ffi/urllib.parse/urllib/parse.py
"""

import collections
from typing import NamedTuple

from _typeshed import Incomplete

__all__ = [
    "urlparse",
    "urlsplit",
    "urlunparse",
    "urlunsplit",
    "urljoin",
    "urldefrag",
    "unquote_to_bytes",
    "unquote",
    "parse_qs",
    "parse_qsl",
    "unquote_plus",
    "quote",
    "quote_plus",
    "quote_from_bytes",
    "urlencode",
]

class _ResultMixinStr:
    """Standard approach to encoding parsed results from str to bytes"""

    __slots__: Incomplete
    def encode(self, encoding: str = "ascii", errors: str = "strict"): ...

class _ResultMixinBytes:
    """Standard approach to decoding parsed results from bytes to str"""

    __slots__: Incomplete
    def decode(self, encoding: str = "ascii", errors: str = "strict"): ...

class _NetlocResultMixinBase:
    """Shared methods for the parsed result objects containing a netloc element"""

    __slots__: Incomplete
    @property
    def username(self): ...
    @property
    def password(self): ...
    @property
    def hostname(self): ...
    @property
    def port(self): ...

class _NetlocResultMixinStr(_NetlocResultMixinBase, _ResultMixinStr):
    __slots__: Incomplete
    @property
    def _userinfo(self): ...
    @property
    def _hostinfo(self): ...

class _NetlocResultMixinBytes(_NetlocResultMixinBase, _ResultMixinBytes):
    __slots__: Incomplete
    @property
    def _userinfo(self): ...
    @property
    def _hostinfo(self): ...

class _DefragResultBase(NamedTuple):
    url: Incomplete
    fragment: Incomplete

class _SplitResultBase(NamedTuple):
    scheme: Incomplete
    netloc: Incomplete
    path: Incomplete
    query: Incomplete
    fragment: Incomplete

class _ParseResultBase(NamedTuple):
    scheme: Incomplete
    netloc: Incomplete
    path: Incomplete
    params: Incomplete
    query: Incomplete
    fragment: Incomplete

ResultBase = _NetlocResultMixinStr

class DefragResult(_DefragResultBase, _ResultMixinStr):
    __slots__: Incomplete
    def geturl(self): ...

class SplitResult(_SplitResultBase, _NetlocResultMixinStr):
    __slots__: Incomplete
    def geturl(self): ...

class ParseResult(_ParseResultBase, _NetlocResultMixinStr):
    __slots__: Incomplete
    def geturl(self): ...

class DefragResultBytes(_DefragResultBase, _ResultMixinBytes):
    __slots__: Incomplete
    def geturl(self): ...

class SplitResultBytes(_SplitResultBase, _NetlocResultMixinBytes):
    __slots__: Incomplete
    def geturl(self): ...

class ParseResultBytes(_ParseResultBase, _NetlocResultMixinBytes):
    __slots__: Incomplete
    def geturl(self): ...

def urlparse(url, scheme: str = "", allow_fragments: bool = True):
    """Parse a URL into 6 components:
    <scheme>://<netloc>/<path>;<params>?<query>#<fragment>
    Return a 6-tuple: (scheme, netloc, path, params, query, fragment).
    Note that we don't break the components up in smaller bits
    (e.g. netloc is a single string) and we don't expand % escapes."""

def urlsplit(url, scheme: str = "", allow_fragments: bool = True):
    """Parse a URL into 5 components:
    <scheme>://<netloc>/<path>?<query>#<fragment>
    Return a 5-tuple: (scheme, netloc, path, query, fragment).
    Note that we don't break the components up in smaller bits
    (e.g. netloc is a single string) and we don't expand % escapes."""

def urlunparse(components):
    """Put a parsed URL back together again.  This may result in a
    slightly different, but equivalent URL, if the URL that was parsed
    originally had redundant delimiters, e.g. a ? with an empty query
    (the draft states that these are equivalent)."""

def urlunsplit(components):
    """Combine the elements of a tuple as returned by urlsplit() into a
    complete URL as a string. The data argument can be any five-item iterable.
    This may result in a slightly different, but equivalent URL, if the URL that
    was parsed originally had unnecessary delimiters (for example, a ? with an
    empty query; the RFC states that these are equivalent)."""

def urljoin(base, url, allow_fragments: bool = True):
    """Join a base URL and a possibly relative URL to form an absolute
    interpretation of the latter."""

def urldefrag(url):
    """Removes any existing fragment from URL.

    Returns a tuple of the defragmented URL and the fragment.  If
    the URL contained no fragments, the second element is the
    empty string.
    """

def unquote_to_bytes(string):
    """unquote_to_bytes('abc%20def') -> b'abc def'."""

def unquote(string, encoding: str = "utf-8", errors: str = "replace"):
    """Replace %xx escapes by their single-character equivalent. The optional
    encoding and errors parameters specify how to decode percent-encoded
    sequences into Unicode characters, as accepted by the bytes.decode()
    method.
    By default, percent-encoded sequences are decoded with UTF-8, and invalid
    sequences are replaced by a placeholder character.

    unquote('abc%20def') -> 'abc def'.
    """

def parse_qs(qs, keep_blank_values: bool = False, strict_parsing: bool = False, encoding: str = "utf-8", errors: str = "replace"):
    """Parse a query given as a string argument.

    Arguments:

    qs: percent-encoded query string to be parsed

    keep_blank_values: flag indicating whether blank values in
        percent-encoded queries should be treated as blank strings.
        A true value indicates that blanks should be retained as
        blank strings.  The default false value indicates that
        blank values are to be ignored and treated as if they were
        not included.

    strict_parsing: flag indicating what to do with parsing errors.
        If false (the default), errors are silently ignored.
        If true, errors raise a ValueError exception.

    encoding and errors: specify how to decode percent-encoded sequences
        into Unicode characters, as accepted by the bytes.decode() method.
    """

def parse_qsl(qs, keep_blank_values: bool = False, strict_parsing: bool = False, encoding: str = "utf-8", errors: str = "replace"):
    """Parse a query given as a string argument.

    Arguments:

    qs: percent-encoded query string to be parsed

    keep_blank_values: flag indicating whether blank values in
        percent-encoded queries should be treated as blank strings.  A
        true value indicates that blanks should be retained as blank
        strings.  The default false value indicates that blank values
        are to be ignored and treated as if they were  not included.

    strict_parsing: flag indicating what to do with parsing errors. If
        false (the default), errors are silently ignored. If true,
        errors raise a ValueError exception.

    encoding and errors: specify how to decode percent-encoded sequences
        into Unicode characters, as accepted by the bytes.decode() method.

    Returns a list, as G-d intended.
    """

def unquote_plus(string, encoding: str = "utf-8", errors: str = "replace"):
    """Like unquote(), but also replace plus signs by spaces, as required for
    unquoting HTML form values.

    unquote_plus('%7e/abc+def') -> '~/abc def'
    """

class Quoter(collections.defaultdict):
    """A mapping from bytes (in range(0,256)) to strings.

    String values are percent-encoded byte values, unless the key < 128, and
    in the "safe" set (either the specified safe set, or default set).
    """

    safe: Incomplete
    def __init__(self, safe) -> None:
        """safe: bytes object."""
    def __repr__(self) -> str: ...
    def __missing__(self, b): ...

def quote(string, safe: str = "/", encoding=None, errors=None):
    """quote(\'abc def\') -> \'abc%20def\'

    Each part of a URL, e.g. the path info, the query, etc., has a
    different set of reserved characters that must be quoted.

    RFC 2396 Uniform Resource Identifiers (URI): Generic Syntax lists
    the following reserved characters.

    reserved    = ";" | "/" | "?" | ":" | "@" | "&" | "=" | "+" |
                  "$" | ","

    Each of these characters is reserved in some component of a URL,
    but not necessarily in all of them.

    By default, the quote function is intended for quoting the path
    section of a URL.  Thus, it will not encode \'/\'.  This character
    is reserved, but in typical usage the quote function is being
    called on a path where the existing slash characters are used as
    reserved characters.

    string and safe may be either str or bytes objects. encoding must
    not be specified if string is a str.

    The optional encoding and errors parameters specify how to deal with
    non-ASCII characters, as accepted by the str.encode method.
    By default, encoding=\'utf-8\' (characters are encoded with UTF-8), and
    errors=\'strict\' (unsupported characters raise a UnicodeEncodeError).
    """

def quote_plus(string, safe: str = "", encoding=None, errors=None):
    """Like quote(), but also replace ' ' with '+', as required for quoting
    HTML form values. Plus signs in the original string are escaped unless
    they are included in safe. It also does not have safe default to '/'.
    """

def quote_from_bytes(bs, safe: str = "/"):
    """Like quote(), but accepts a bytes object rather than a str, and does
    not perform string-to-bytes encoding.  It always returns an ASCII string.
    quote_from_bytes(b'abc def?') -> 'abc%20def%3f'
    """

def urlencode(query, doseq: bool = False, safe: str = "", encoding=None, errors=None):
    """Encode a dict or sequence of two-element tuples into a URL query string.

    If any values in the query arg are sequences and doseq is true, each
    sequence element is converted to a separate parameter.

    If the query arg is a sequence of two-element tuples, the order of the
    parameters in the output will match the order of parameters in the
    input.

    The components of a query arg may each be either a string or a bytes type.
    When a component is a string, the safe, encoding and error parameters are
    sent to the quote_plus function for encoding.
    """
