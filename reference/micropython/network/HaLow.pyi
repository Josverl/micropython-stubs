"""802.11ah station interface, present only in builds with HaLow support."""

from typing import Literal, Sequence, overload

from _typeshed import ReadableBuffer, WriteableBuffer

class HaLow:
    IF_STA: int
    MORSE_MICRO: int
    SEC_OPEN: int
    SEC_OWE: int
    SEC_SAE: int
    SEC_WPA3: int
    STAT_IDLE: int
    STAT_CONNECTING: int
    STAT_NOIP: int
    STAT_GOT_IP: int
    STAT_CONNECT_FAIL: int
    PM_NONE: int
    PM_POWERSAVE: int
    TWT_REQUEST: int
    TWT_SUGGEST: int
    TWT_DEMAND: int
    DUTY_CYCLE_SPREAD: int
    DUTY_CYCLE_BURST: int

    def __init__(self, interface: int = ..., phy: int = ...) -> None:
        """phy may be omitted only when exactly one PHY is compiled in."""
        ...
    @overload
    def active(self, /) -> bool: ...
    @overload
    def active(self, is_active: bool | int, /) -> None: ...
    def connect(
        self,
        ssid: str | ReadableBuffer,
        key: str | ReadableBuffer | None = None,
        *,
        security: int | None = None,
        bssid: ReadableBuffer | None = None,
    ) -> None: ...
    def disconnect(self, /) -> None: ...
    def deinit(self, /) -> None: ...
    def isconnected(self, /) -> bool: ...
    def scan(self, /) -> list[tuple[bytes, bytes, int, int, int, int]]: ...
    def send_ethernet(self, buf: ReadableBuffer, /) -> None: ...
    @overload
    def ioctl(self, buf: WriteableBuffer, /) -> int: ...
    @overload
    def ioctl(self, cmd: object, buf: WriteableBuffer, /) -> int:
        """cmd is ignored; the writable buffer carries the command and response."""
        ...
    @overload
    def status(self, /) -> int: ...
    @overload
    def status(self, param: Literal["rssi"], /) -> int: ...
    @overload
    def status(self, param: Literal["bssid"], /) -> bytes: ...
    @overload
    def status(self, param: Literal["duty_cycle"], /) -> tuple[int, int, int, int]: ...
    @overload
    def status(self, param: Literal["rates"], /) -> list[tuple[int, int, int, int, int]]: ...
    @overload
    def ifconfig(self, /) -> tuple[str, str, str, str]: ...
    @overload
    def ifconfig(self, config: Sequence[str] | Literal["dhcp"], /) -> None: ...
    @overload
    def ipconfig(self, param: Literal["dhcp4", "has_dhcp4", "dhcp6", "autoconf6"], /) -> bool: ...
    @overload
    def ipconfig(self, param: Literal["has_autoconf6"], /) -> bool | None: ...
    @overload
    def ipconfig(self, param: Literal["addr4"], /) -> tuple[str, str]: ...
    @overload
    def ipconfig(self, param: Literal["addr6"], /) -> list[tuple[str, int, int, int]]: ...
    @overload
    def ipconfig(self, param: Literal["gw4"], /) -> str: ...
    @overload
    def ipconfig(
        self,
        *,
        dhcp4: bool = ...,
        dhcp6: bool = ...,
        autoconf6: bool = ...,
        addr4: str | Sequence[str] | None = ...,
        addr6: str | None = ...,
        gw4: str = ...,
    ) -> None: ...
    @overload
    def config(self, param: Literal["mac"], /) -> bytes: ...
    @overload
    def config(self, param: Literal["ssid", "essid", "hostname"], /) -> str: ...
    @overload
    def config(self, param: Literal["version"], /) -> tuple[str, str, str]: ...
    @overload
    def config(self, param: Literal["ampdu", "sgi", "subbands", "wnm_powerdown"], /) -> bool: ...
    @overload
    def config(
        self,
        param: Literal[
            "channel",
            "bandwidth",
            "rts_threshold",
            "fragment_threshold",
            "listen_interval",
            "txpower",
            "duty_cycle",
            "pm",
            "ps_timeout",
        ],
        /,
    ) -> int: ...
    @overload
    def config(
        self,
        *,
        hostname: str = ...,
        pm: int = ...,
        ps_timeout: int = ...,
        txpower: int = ...,
        ampdu: bool = ...,
        sgi: bool = ...,
        subbands: bool = ...,
        rts_threshold: int = ...,
        fragment_threshold: int = ...,
        listen_interval: int = ...,
        duty_cycle: int = ...,
        twt: Sequence[int] = ...,
        wnm_sleep: bool = ...,
        wnm_powerdown: bool = ...,
        health_check: Sequence[int] = ...,
        fixed_rate: Sequence[int] = ...,
        trace: int = ...,
    ) -> None: ...
