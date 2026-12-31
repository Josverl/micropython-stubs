""" """

from __future__ import annotations

from typing import overload

from _typeshed import Incomplete
from typing_extensions import Awaitable, TypeAlias, TypeVar

class PinMux:
    """A pin/function encoding; names require generated pinmux definitions."""

    @overload
    def __init__(self, func: str | int, /) -> None: ...
    @overload
    def __init__(self, pin: int, function: int, /) -> None: ...
