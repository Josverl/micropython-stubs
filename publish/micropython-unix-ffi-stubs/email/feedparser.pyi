"""
Module: 'email.feedparser' from micropython-lib

location: unix-ffi/email.feedparser/email/feedparser.py
"""

from collections.abc import Generator

from _typeshed import Incomplete

__all__ = ["FeedParser", "BytesFeedParser"]

class BufferedSubFile:
    """A file-ish object that can have new data loaded into it.

    You can also push and pop line-matching predicates onto a stack.  When the
    current predicate matches the current line, a false EOF response
    (i.e. empty string) is returned instead.  This lets the parser adhere to a
    simple abstraction -- it parses until EOF closes the current message.
    """

    _partial: str
    _lines: Incomplete
    _eofstack: Incomplete
    _closed: bool
    def __init__(self) -> None: ...
    def push_eof_matcher(self, pred) -> None: ...
    def pop_eof_matcher(self): ...
    def close(self) -> None: ...
    def readline(self): ...
    def unreadline(self, line) -> None: ...
    def push(self, data) -> None:
        """Push some new data into this object."""
    def pushlines(self, lines) -> None: ...
    def __iter__(self): ...
    def __next__(self): ...

class FeedParser:
    """A feed-style parser of email."""

    _factory: Incomplete
    policy: Incomplete
    _factory_kwds: Incomplete
    _input: Incomplete
    _msgstack: Incomplete
    _parse: Incomplete
    _cur: Incomplete
    _last: Incomplete
    _headersonly: bool
    def __init__(self, _factory=..., policy=...) -> None:
        """_factory is called with no arguments to create a new message obj

        The policy keyword specifies a policy object that controls a number of
        aspects of the parser's operation.  The default policy maintains
        backward compatibility.

        """
    def _set_headersonly(self) -> None: ...
    def feed(self, data) -> None:
        """Push more data into the parser."""
    def _call_parse(self) -> None: ...
    def close(self):
        """Parse all remaining data and return the root message object."""
    def _new_message(self) -> None: ...
    def _pop_message(self): ...
    def _parsegen(self) -> Generator[Incomplete]: ...
    def _parse_headers(self, lines) -> None: ...

class BytesFeedParser(FeedParser):
    """Like FeedParser, but feed accepts bytes."""
    def feed(self, data) -> None: ...
