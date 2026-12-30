""" """

from __future__ import annotations

from typing import Literal, Sequence, overload

from _typeshed import Incomplete, ReadableBuffer, WriteableBuffer
from typing_extensions import Awaitable, TypeAlias, TypeVar

class HaLow:
    """
    Create a HaLow network interface object.  The only supported interface is
    ``network.HaLow.IF_STA`` (station), which is the default.

    *phy* selects the transceiver driver, as one of the ``HaLow.<PHY>``
    constants (e.g. ``HaLow.MORSE_MICRO``).  If the firmware was built with a
    single PHY it is the default and *phy* may be omitted; if it was built with
    more than one, *phy* is required.  Passing a PHY that was not built in
    raises ``ValueError``.
    """

    IF_STA: Incomplete
    """Interface identifier, for the constructor."""
    MORSE_MICRO: Incomplete
    """\
    PHY (transceiver driver) identifier, for the constructor's ``phy``
    argument.  ``MORSE_MICRO`` selects the Morse Micro MM6108/MM8108 driver.
    A constant is present only for a PHY that was built into the firmware, so
    the available identifiers depend on the build (``MORSE_MICRO`` is the only
    one at present).
    """
    SEC_OPEN: Incomplete
    """\
    Security modes.  ``SEC_OWE`` is opportunistic wireless encryption
    (unauthenticated but encrypted) and ``SEC_SAE`` is WPA3; ``SEC_WPA3`` is an
    alias for ``SEC_SAE``.  802.11ah does not define WPA2-PSK.
    """
    SEC_OWE: Incomplete
    """\
    Security modes.  ``SEC_OWE`` is opportunistic wireless encryption
    (unauthenticated but encrypted) and ``SEC_SAE`` is WPA3; ``SEC_WPA3`` is an
    alias for ``SEC_SAE``.  802.11ah does not define WPA2-PSK.
    """
    SEC_SAE: Incomplete
    """\
    Security modes.  ``SEC_OWE`` is opportunistic wireless encryption
    (unauthenticated but encrypted) and ``SEC_SAE`` is WPA3; ``SEC_WPA3`` is an
    alias for ``SEC_SAE``.  802.11ah does not define WPA2-PSK.
    """
    SEC_WPA3: Incomplete
    """\
    Security modes.  ``SEC_OWE`` is opportunistic wireless encryption
    (unauthenticated but encrypted) and ``SEC_SAE`` is WPA3; ``SEC_WPA3`` is an
    alias for ``SEC_SAE``.  802.11ah does not define WPA2-PSK.
    """
    TWT_REQUEST: Incomplete
    """How firmly a Target Wake Time agreement is asked for."""
    TWT_SUGGEST: Incomplete
    """How firmly a Target Wake Time agreement is asked for."""
    TWT_DEMAND: Incomplete
    """How firmly a Target Wake Time agreement is asked for."""
    DUTY_CYCLE_SPREAD: Incomplete
    """\
    Duty cycle modes.  Where regulation limits air time, ``DUTY_CYCLE_SPREAD``
    spreads it evenly and ``DUTY_CYCLE_BURST`` makes it available in bursts.
    Regions without a limit are unaffected.
    """
    DUTY_CYCLE_BURST: Incomplete
    """\
    Duty cycle modes.  Where regulation limits air time, ``DUTY_CYCLE_SPREAD``
    spreads it evenly and ``DUTY_CYCLE_BURST`` makes it available in bursts.
    Regions without a limit are unaffected.
    """
    STAT_IDLE: Incomplete
    """\
    Link states, as returned by :meth:`HaLow.status()`.  ``STAT_NOIP`` means
    associated but without an address yet; :meth:`HaLow.isconnected()` is only
    true at ``STAT_GOT_IP``.
    """
    STAT_CONNECTING: Incomplete
    """\
    Link states, as returned by :meth:`HaLow.status()`.  ``STAT_NOIP`` means
    associated but without an address yet; :meth:`HaLow.isconnected()` is only
    true at ``STAT_GOT_IP``.
    """
    STAT_NOIP: Incomplete
    """\
    Link states, as returned by :meth:`HaLow.status()`.  ``STAT_NOIP`` means
    associated but without an address yet; :meth:`HaLow.isconnected()` is only
    true at ``STAT_GOT_IP``.
    """
    STAT_GOT_IP: Incomplete
    """\
    Link states, as returned by :meth:`HaLow.status()`.  ``STAT_NOIP`` means
    associated but without an address yet; :meth:`HaLow.isconnected()` is only
    true at ``STAT_GOT_IP``.
    """
    STAT_CONNECT_FAIL: Incomplete
    """\
    Link states, as returned by :meth:`HaLow.status()`.  ``STAT_NOIP`` means
    associated but without an address yet; :meth:`HaLow.isconnected()` is only
    true at ``STAT_GOT_IP``.
    """
    PM_NONE: Incomplete
    """\
    Power management modes.  The default is ``PM_NONE``, in which the
    transceiver is always listening and the interface behaves like any other
    network interface.
    
    ``PM_POWERSAVE`` puts the interface into a **transmit-only mode**, intended
    for battery powered sensors that wake, send, and sleep again.  A dozing
    transceiver is not listening, so in this mode:
    
    * the interface cannot be reached by an incoming connection;
    * :meth:`HaLow.scan` fails with ``EPERM``, as probe responses cannot be
    received;
    * association takes considerably longer.
    
    Outgoing connections and the replies to them continue to work.  How long
    the transceiver stays awake after activity is set by the ``ps_timeout``
    configuration option.
    
    Associating with power saving already enabled is slow and unreliable, as
    the transceiver is dozing while it tries.  Associate first and enable it
    afterwards::
    
    nic.active(True)
    nic.connect(ssid, key)
    while not nic.isconnected():
    pass
    nic.config(pm=network.HaLow.PM_POWERSAVE)
    """
    PM_POWERSAVE: Incomplete
    """\
    Power management modes.  The default is ``PM_NONE``, in which the
    transceiver is always listening and the interface behaves like any other
    network interface.
    
    ``PM_POWERSAVE`` puts the interface into a **transmit-only mode**, intended
    for battery powered sensors that wake, send, and sleep again.  A dozing
    transceiver is not listening, so in this mode:
    
    * the interface cannot be reached by an incoming connection;
    * :meth:`HaLow.scan` fails with ``EPERM``, as probe responses cannot be
    received;
    * association takes considerably longer.
    
    Outgoing connections and the replies to them continue to work.  How long
    the transceiver stays awake after activity is set by the ``ps_timeout``
    configuration option.
    
    Associating with power saving already enabled is slow and unreliable, as
    the transceiver is dozing while it tries.  Associate first and enable it
    afterwards::
    
    nic.active(True)
    nic.connect(ssid, key)
    while not nic.isconnected():
    pass
    nic.config(pm=network.HaLow.PM_POWERSAVE)
    """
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
    ) -> None:
        """
        Connect to a network.  ``security`` is one of the ``HaLow.SEC_*`` constants;
        when it is not given, an open network is assumed if no key is supplied and
        ``SEC_SAE`` otherwise.  802.11ah has no WPA2-PSK, so a passphrase always
        means SAE (WPA3).
        """
        ...
    def disconnect(self, /) -> None:
        """
        Disconnect from the currently connected network.
        """
        ...
    def deinit(self, /) -> None:
        """
        Deactivate the interface and release the memory the driver allocated.
        """
        ...
    def scan(self, /) -> list[tuple[bytes, bytes, int, int, int, int]]:
        """
        Scan for available networks.  Only usable on ``IF_STA``.

        Sweeps every channel in the regulatory domain and returns what it found, up
        to 32 networks; a sweep that sees more drops the rest.  It takes around
        5 seconds in the United States.  Most of that is dwell time:
        the sweep waits longer than a beacon interval on each channel, because a
        shorter visit misses networks that are plainly there.

        Fails with ``EBUSY`` while a connection is in progress or established, as
        the radio cannot scan and hold a link at the same time; call
        :meth:`HaLow.disconnect()` first.  Fails with ``EPERM`` when power saving is
        enabled; see ``HaLow.PM_NONE``.

        Returns a list of tuples with the fields
        ``(ssid, bssid, channel, rssi, security, hidden)``, where ``security`` is one
        of the ``SEC_*`` constants.

        ``channel`` is the S1G channel the beacon was *received* on, and is ``0``
        for an access point operating outside the local regulatory plan.  An access
        point using a wide channel beacons on its primary channel so that narrowband
        stations can hear it, so this is not its operating channel: an 8 MHz access
        point whose management page reports 916 MHz is seen here on its primary
        channel, 1 MHz lower.  Use ``config('channel')`` and ``config('bandwidth')``
        once associated to read the operating channel itself.
        """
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
    def isconnected(self, /) -> bool:
        """
        Returns ``True`` when connected to an AP *and* an IP address has been
        obtained.
        """
        ...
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
    @overload
    def ioctl(self, buf: WriteableBuffer, /) -> int: ...
    @overload
    def ioctl(self, cmd: object, buf: WriteableBuffer, /) -> int:
        """
        Execute a vendor command.  ``buf`` holds the command on entry and receives
        the response, so it must be a writable buffer large enough for both; the
        length of the response is returned.  ``cmd`` is reserved and should be
        ``None``, as the transceiver's test interface has no command code.

        The command format is defined by Morse Micro's tooling rather than here.
        Intended for certification work, where it is used together with the
        ``fixed_rate`` configuration option.
        """
        ...
