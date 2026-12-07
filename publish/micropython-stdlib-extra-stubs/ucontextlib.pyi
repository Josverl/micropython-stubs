"""
Module: 'ucontextlib' from micropython-lib

location: micropython/ucontextlib/ucontextlib.py
"""

import types

from _typeshed import Incomplete

class ContextDecorator:
    """A base class or mixin that enables context managers to work as decorators."""
    def _recreate_cm(self):
        """Return a recreated instance of self.

        Allows an otherwise one-shot context manager like
        _GeneratorContextManager to support use as
        a decorator via implicit recreation.

        This is a private interface just for _GeneratorContextManager.
        See issue #11647 for details.
        """
    def __call__(self, func): ...

class _GeneratorContextManager(ContextDecorator):
    """Helper for @contextmanager decorator."""

    gen: Incomplete
    def __init__(self, func, *args, **kwds) -> None: ...
    def _recreate_cm(self): ...
    def __enter__(self): ...
    def __exit__(self, type: type[BaseException] | None, value: BaseException | None, traceback: types.TracebackType | None): ...

def contextmanager(func):
    """@contextmanager decorator.

    Typical usage:

        @contextmanager
        def some_generator(<arguments>):
            <setup>
            try:
                yield <value>
            finally:
                <cleanup>

    This makes this:

        with some_generator(<arguments>) as <variable>:
            <body>

    equivalent to this:

        <setup>
        try:
            <variable> = <value>
            <body>
        finally:
            <cleanup>

    """
