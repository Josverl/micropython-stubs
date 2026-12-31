""" """

from __future__ import annotations

from typing import ClassVar

from _mpy_shed import AnyReadableBuf, mp_available
from _typeshed import Incomplete
from framebuf import FrameBuffer
from typing_extensions import Awaitable, TypeAlias, TypeVar

class Display:
    """Access a display by devicetree name or its index in zephyr,displays."""

    ORIENTATION_NORMAL: ClassVar[int]
    ORIENTATION_90: ClassVar[int]
    ORIENTATION_180: ClassVar[int]
    ORIENTATION_270: ClassVar[int]
    FORMAT_RGB_888: ClassVar[int]
    FORMAT_MONO01: ClassVar[int]
    FORMAT_MONO10: ClassVar[int]
    FORMAT_ARGB_8888: ClassVar[int]
    FORMAT_RGB_565: ClassVar[int]
    FORMAT_RGB_565X: ClassVar[int]
    FORMAT_L_8: ClassVar[int]
    FORMAT_AL_88: ClassVar[int]
    FORMAT_XRGB_8888: ClassVar[int]
    FORMAT_BGR_888: ClassVar[int]
    FORMAT_ABGR_8888: ClassVar[int]
    FORMAT_RGBA_8888: ClassVar[int]
    FORMAT_BGRA_8888: ClassVar[int]
    FORMAT_I_4: ClassVar[int]
    FORMAT_L_4: ClassVar[int]
    def __init__(self, id: int | str, /) -> None: ...
    def write(self, buf: AnyReadableBuf, x: int = 0, y: int = 0, size_x: int = ..., size_y: int = ..., /) -> int:
        """
        Write a buffer-protocol object in the Display's Pixel Format to the display.

        Optionally x and y position, x size, and y size can be specified.
        """
        ...
    def rgb(self, r: int, g: int, b: int, /) -> int:
        """
        Convert a RGB color to the Display's Pixel Format.
        """
        ...
    def capabilities(self) -> tuple[int, int, tuple[int, ...], int, int, tuple[str, ...], int]:
        """
        Retrieve a tuple describing the display in the format:

        ``(X Size, Y Size, Supported PFs, Current PF, Current Orientation, Misc Characteristics, Current PF as framebuf format)``
        """
        ...
    def format(self, format: int = ..., /) -> int:
        """
        Get and set the Pixel Format of the Display.
        """
        ...
    def blanking(self, value: bool, /) -> None:
        """
        Enable or disable blanking.
        """
        ...
    def clear(self) -> None:
        """
        Clear the Display.
        """
        ...
    def set_brightness(self, value: int, /) -> None:
        """
        Set the Display's brightness from ``0`` to ``255``.
        """
        ...
    def set_contrast(self, value: int, /) -> None:
        """
        Set the Display's contrast from ``0`` to ``255``.
        """
        ...
    def orientation(self, orientation: int = ..., /) -> int:
        """
        Get and set the Orientation of the Display.
        """
        ...
    def as_framebuf(self) -> _DisplayFrameBuffer:
        """
        If :mod:`framebuf` is enabled, generate a :class:`framebuf.FrameBuffer` instance augmented with a ``show()`` function that directly maps to the display with the currently configured settings.
        """
        ...

# Keep the private typing declaration when enriching flattened firmware stubs.
@mp_available(port="zephyr", macro="MICROPY_PY_FRAMEBUF")
class _DisplayFrameBuffer(FrameBuffer):
    """The dynamically created FrameBuffer subclass, not a zephyr export."""

    display: Display

    def show(self) -> None: ...
