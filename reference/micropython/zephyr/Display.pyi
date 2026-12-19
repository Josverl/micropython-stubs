"""Zephyr Display API (CONFIG_DISPLAY), including optional framebuf support."""

from __future__ import annotations

from typing import ClassVar

from _mpy_shed import AnyReadableBuf, mp_available
from framebuf import FrameBuffer

# Keep the private typing declaration when enriching flattened firmware stubs.
@mp_available(port="zephyr", macro="MICROPY_PY_FRAMEBUF")
class _DisplayFrameBuffer(FrameBuffer):
    """The dynamically created FrameBuffer subclass, not a zephyr export."""

    display: Display

    def show(self) -> None: ...

class Display:
    """Access a display by devicetree name or its index in zephyr,displays."""

    display_count: ClassVar[int]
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
    # Additional formats depend on the Zephyr version's pixel-format definitions.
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
        """Write pixels; omitted sizes use display width and buffer length."""
        ...

    def rgb(self, r: int, g: int, b: int, /) -> int: ...
    def capabilities(self) -> tuple[int, int, tuple[int, ...], int, int, tuple[str, ...], int]:
        """Return size, supported/current formats, orientation, flags and framebuf format."""
        ...

    def format(self, format: int = ..., /) -> int:
        """Optionally set the pixel format, then return the current format."""
        ...

    def blanking(self, value: bool, /) -> None: ...
    def clear(self) -> None: ...
    def set_brightness(self, value: int, /) -> None: ...
    def set_contrast(self, value: int, /) -> None: ...
    def orientation(self, orientation: int = ..., /) -> int:
        """Optionally set the orientation, then return the current orientation."""
        ...

    def as_framebuf(self) -> _DisplayFrameBuffer:
        """Return a nominal FrameBuffer with show() (requires MICROPY_PY_FRAMEBUF)."""
        ...
