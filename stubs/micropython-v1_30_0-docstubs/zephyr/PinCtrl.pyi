""" """

from __future__ import annotations

from typing import List

from _typeshed import Incomplete
from typing_extensions import Awaitable, TypeAlias, TypeVar

class PinCtrl:
    """Configure a pin function; supported electrical settings depend on the SoC."""

    MUXES: List
    """If the platform supports it, this contains a list of all possible :ref:`zephyr.PinMux <zephyr.PinMux>` instances."""
    def __init__(
        self,
        func: PinMux | str | int,
        mode: int = 0,
        pull: int | None = None,
        drive: int = 0,
        schmitt: bool = False,
        slew: int = 0,
    ) -> None: ...
    def pinmux(self) -> PinMux:
        """
        Returns the :ref:`zephyr.PinMux <zephyr.PinMux>` instance used by this PinCtrl.
        """
        ...
