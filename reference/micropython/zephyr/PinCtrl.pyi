"""Runtime pin configuration (CONFIG_MICROPY_DYNAMIC_PINCTRL)."""

from __future__ import annotations

from typing import ClassVar

from .PinMux import PinMux

class PinCtrl:
    """Configure a pin function; supported electrical settings depend on the SoC."""

    MUXES: ClassVar[tuple[PinMux, ...]]
    """Available when CONFIG_MICROPY_DYNAMIC_PINCTRL_GENERATE_PINMUX is enabled."""

    def __init__(
        self,
        func: PinMux | str | int,
        mode: int = 0,
        pull: int | None = None,
        drive: int = 0,
        schmitt: bool = False,
        slew: int = 0,
    ) -> None: ...
    def pinmux(self) -> PinMux: ...
