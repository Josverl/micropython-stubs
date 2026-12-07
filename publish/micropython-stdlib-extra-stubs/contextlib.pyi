"""
Module: 'contextlib' from micropython-lib

location: python-stdlib/contextlib/contextlib.py
"""

import types
from collections import deque as deque

from _typeshed import Incomplete
from ucontextlib import *

class closing:
    """Context to automatically close something at the end of a block.

    Code like this::

        with closing(<module>.open(<arguments>)) as f:
            <block>

    is equivalent to this::

        f = <module>.open(<arguments>)
        try:
            <block>
        finally:
            f.close()

    """

    thing: Incomplete
    def __init__(self, thing) -> None: ...
    def __enter__(self): ...
    def __exit__(self, *exc_info) -> None: ...

class suppress:
    """Context manager to suppress specified exceptions

    After the exception is suppressed, execution proceeds with the next
    statement following the with statement.

         with suppress(FileNotFoundError):
             os.remove(somefile)
         # Execution still resumes here if the file was already removed
    """

    _exceptions: Incomplete
    def __init__(self, *exceptions) -> None: ...
    def __enter__(self) -> None: ...
    def __exit__(self, exctype: type[BaseException] | None, excinst: BaseException | None, exctb: types.TracebackType | None): ...

class ExitStack:
    """Context manager for dynamic management of a stack of exit callbacks

    For example:

        with ExitStack() as stack:
            files = [stack.enter_context(open(fname)) for fname in filenames]
            # All opened files will automatically be closed at the end of
            # the with statement, even if attempts to open files later
            # in the list raise an exception

    """

    _exit_callbacks: Incomplete
    def __init__(self) -> None: ...
    def pop_all(self):
        """Preserve the context stack by transferring it to a new instance"""
    def _push_cm_exit(self, cm, cm_exit):
        """Helper to correctly register callbacks to __exit__ methods"""
    def push(self, exit):
        """Registers a callback with the standard __exit__ method signature

        Can suppress exceptions the same way __exit__ methods can.

        Also accepts any object with an __exit__ method (registering a call
        to the method instead of the object itself)
        """
    def callback(self, callback, *args, **kwds):
        """Registers an arbitrary callback and arguments.

        Cannot suppress exceptions.
        """
    def enter_context(self, cm):
        """Enters the supplied context manager

        If successful, also pushes its __exit__ method as a callback and
        returns the result of the __enter__ method.
        """
    def close(self) -> None:
        """Immediately unwind the context stack"""
    def __enter__(self): ...
    def __exit__(self, *exc_details): ...
