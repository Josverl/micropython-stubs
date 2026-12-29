"""
Network configuration.

MicroPython module: https://docs.micropython.org/en/v1.29.0/library/network.html

This module provides network drivers and routing configuration. To use this
module, a MicroPython variant/build with network capabilities must be installed.
Network drivers for specific hardware are available within this module and are
used to configure hardware network interface(s). Network services provided
by configured interfaces are then available for use via the :mod:`socket`
module.

For example::

    # connect/ show IP config a specific network interface
    # see below for examples of specific drivers
    import network
    import time
    nic = network.Driver(...)
    if not nic.isconnected():
        nic.connect()
        print("Waiting for connection...")
        while not nic.isconnected():
            time.sleep(1)
    print(nic.ipconfig("addr4"))

    # now use socket as usual
    import socket
    addr = socket.getaddrinfo('micropython.org', 80)[0][-1]
    s = socket.socket()
    s.connect(addr)
    s.send(b'GET / HTTP/1.1\r\nHost: micropython.org\r\n\r\n')
    data = s.recv(1000)
    s.close()
"""

# source version: v1.29.0
# origin module:: repos/micropython/docs/library/network.rst
from __future__ import annotations
from _typeshed import ReadableBuffer, WriteableBuffer, Incomplete
from typing import Literal, Sequence, overload, Any, List, Optional, Tuple
from typing_extensions import TypeVar, TypeAlias, Awaitable
from typing import Protocol
from network.WLAN import WLAN
from network.WLANWiPy import WLANWiPy
from network.WIZNET5K import WIZNET5K
from network.LAN import LAN
from network.PPP import PPP
from network.USBD_NCM import USBD_NCM
from abc import abstractmethod
from network.HaLow import HaLow

STA_IF: int
AP_IF: int
STAT_IDLE: int
STAT_CONNECTING: int
STAT_WRONG_PASSWORD: int
STAT_NO_AP_FOUND: int
STAT_CONNECT_FAIL: int
STAT_GOT_IP: int

class AbstractNIC(Protocol):
    """
    Common network adapter interface
    ================================

    This section describes an (implied) abstract base class for all network
    interface classes implemented by :term:`MicroPython ports <MicroPython port>`
    for different hardware. This means that MicroPython does not actually
    provide ``AbstractNIC`` class, but any actual NIC class, as described
    in the following sections, implements methods as described here.
    """
    @abstractmethod
    def __init__(self, id: Any = None, /, *args: Any, **kwargs: Any) -> None:
        """
        Instantiate a network interface object. Parameters are network interface
        dependent. If there are more than one interface of the same type, the first
        parameter should be `id`.
        """

    @overload
    @abstractmethod
    def active(self, /) -> bool:
        """
        Activate ("up") or deactivate ("down") the network interface, if
        a boolean argument is passed. Otherwise, query current state if
        no argument is provided. Most other methods require an active
        interface (behaviour of calling them on inactive interface is
        undefined).
        """

    @overload
    @abstractmethod
    def active(self, is_active: bool | int, /) -> None:
        """
        Activate ("up") or deactivate ("down") the network interface, if
        a boolean argument is passed. Otherwise, query current state if
        no argument is provided. Most other methods require an active
        interface (behaviour of calling them on inactive interface is
        undefined).
        """

    @overload
    @abstractmethod
    def connect(self, key: str | None = None, /, **kwargs: Any) -> None:
        """
        Connect the interface to a network. This method is optional, and
        available only for interfaces which are not "always connected".
        If no parameters are given, connect to the default (or the only)
        service. If a single parameter is given, it is the primary identifier
        of a service to connect to. It may be accompanied by a key
        (password) required to access said service. There can be further
        arbitrary keyword-only parameters, depending on the networking medium
        type and/or particular device. Parameters can be used to: a)
        specify alternative service identifier types; b) provide additional
        connection parameters. For various medium types, there are different
        sets of predefined/recommended parameters, among them:

        * WiFi: *bssid* keyword to connect to a specific BSSID (MAC address)
        """

    @overload
    @abstractmethod
    def connect(self, service_id: Any, key: str | None = None, /, **kwargs: Any) -> None:
        """
        Connect the interface to a network. This method is optional, and
        available only for interfaces which are not "always connected".
        If no parameters are given, connect to the default (or the only)
        service. If a single parameter is given, it is the primary identifier
        of a service to connect to. It may be accompanied by a key
        (password) required to access said service. There can be further
        arbitrary keyword-only parameters, depending on the networking medium
        type and/or particular device. Parameters can be used to: a)
        specify alternative service identifier types; b) provide additional
        connection parameters. For various medium types, there are different
        sets of predefined/recommended parameters, among them:

        * WiFi: *bssid* keyword to connect to a specific BSSID (MAC address)
        """
    @abstractmethod
    def disconnect(self) -> None:
        """
        Disconnect from network.
        """
        ...
    @abstractmethod
    def isconnected(self) -> bool:
        """
        Returns ``True`` if connected to network, otherwise returns ``False``.
        """
        ...
    @abstractmethod
    def scan(self, **kwargs: Any) -> List[Tuple]:
        """
        Scan for the available network services/connections. Returns a
        list of tuples with discovered service parameters. For various
        network media, there are different variants of predefined/
        recommended tuple formats, among them:

        * WiFi: (ssid, bssid, channel, RSSI, security, hidden). There
          may be further fields, specific to a particular device.

        The function may accept additional keyword arguments to filter scan
        results (e.g. scan for a particular service, on a particular channel,
        for services of a particular set, etc.), and to affect scan
        duration and other parameters. Where possible, parameter names
        should match those in connect().
        """
        ...

    @overload
    @abstractmethod
    def status(self) -> Any:
        """
        Query dynamic status information of the interface.  When called with no
        argument the return value describes the network link status.  Otherwise
        *param* should be a string naming the particular status parameter to
        retrieve.

        The return types and values are dependent on the network
        medium/technology.  Some of the parameters that may be supported are:

        * WiFi STA: use ``'rssi'`` to retrieve the RSSI of the AP signal
        * WiFi AP: use ``'stations'`` to retrieve a list of all the STAs
          connected to the AP.  The list contains tuples of the form
          (MAC, RSSI).
        """

    @overload
    @abstractmethod
    def status(self, param: str, /) -> Any:
        """
        Query dynamic status information of the interface.  When called with no
        argument the return value describes the network link status.  Otherwise
        *param* should be a string naming the particular status parameter to
        retrieve.

        The return types and values are dependent on the network
        medium/technology.  Some of the parameters that may be supported are:

        * WiFi STA: use ``'rssi'`` to retrieve the RSSI of the AP signal
        * WiFi AP: use ``'stations'`` to retrieve a list of all the STAs
          connected to the AP.  The list contains tuples of the form
          (MAC, RSSI).
        """
    def ipconfig(self, param) -> Incomplete:
        """
        Get or set interface-specific IP-configuration interface parameters.
        Supported parameters are the following (availability of a particular
        parameter depends on the port and the specific network interface):

        * ``dhcp4`` (``True/False``) obtain an IPv4 address, gateway and dns
          server via DHCP. This method does not block and wait for an address
          to be obtained. To check if an address was obtained, use the read-only
          property ``has_dhcp4``.
        * ``gw4`` Get/set the IPv4 default-gateway.
        * ``dhcp6`` (``True/False``) obtain a DNS server via stateless DHCPv6.
          Obtaining IP Addresses via DHCPv6 is currently not implemented.
        * ``autoconf6`` (``True/False``) obtain a stateless IPv6 address via
          the network prefix shared in router advertisements. To check if a
          stateless address was obtained, use the read-only
          property ``has_autoconf6``.
        * ``addr4`` (e.g. ``192.168.0.4/24``) obtain the current IPv4 address
          and network mask as ``(ip, subnet)``-tuple, regardless of how this
          address was obtained. This method can be used to set a static IPv4
          address either as ``(ip, subnet)``-tuple or in CIDR-notation.
        * ``addr6`` (e.g. ``fe80::1234:5678``) obtain a list of current IPv6
          addresses as ``(ip, state, preferred_lifetime, valid_lifetime)``-tuple.
          This include link-local, slaac and static addresses.
          ``preferred_lifetime`` and ``valid_lifetime`` represent the remaining
          valid and preferred lifetime of each IPv6 address, in seconds.
          ``state`` indicates the current state of the address:

          * ``0x08`` - ``0x0f`` indicates the address is tentative, counting the
            number of probes sent.
          * ``0x10`` The address is deprecated (but still valid)
          * ``0x30`` The address is preferred (and valid)
          * ``0x40`` The address is duplicated and can not be used.

          This method can be used to set a static IPv6
          address, by setting this parameter to the address, like ``fe80::1234:5678``.
        """
        ...

    @overload
    @abstractmethod
    def ifconfig(self) -> tuple[str, str, str, str]:
        """
        ``Note:`` This function is deprecated, use `ipconfig()` instead.

        Get/set IP-level network interface parameters: IP address, subnet mask,
        gateway and DNS server. When called with no arguments, this method returns
        a 4-tuple with the above information. To set the above values, pass a
        4-tuple with the required information.  For example::

         nic.ifconfig(('192.168.0.4', '255.255.255.0', '192.168.0.1', '8.8.8.8'))
        """

    @overload
    @abstractmethod
    def ifconfig(self, ip_mask_gateway_dns: tuple[str, str, str, str], /) -> None:
        """
        ``Note:`` This function is deprecated, use `ipconfig()` instead.

        Get/set IP-level network interface parameters: IP address, subnet mask,
        gateway and DNS server. When called with no arguments, this method returns
        a 4-tuple with the above information. To set the above values, pass a
        4-tuple with the required information.  For example::

         nic.ifconfig(('192.168.0.4', '255.255.255.0', '192.168.0.1', '8.8.8.8'))
        """

    @overload
    @abstractmethod
    def config(self, param: str, /) -> Any:
        """
        Get or set general network interface parameters. These methods allow to work
        with additional parameters beyond standard IP configuration (as dealt with by
        `ipconfig()`). These include network-specific and hardware-specific
        parameters. For setting parameters, the keyword argument
        syntax should be used, and multiple parameters can be set at once. For
        querying, a parameter name should be quoted as a string, and only one
        parameter can be queried at a time::

         # Set WiFi access point name (formally known as SSID) and WiFi channel
         ap.config(ssid='My AP', channel=11)
         # Query params one by one
         print(ap.config('ssid'))
         print(ap.config('channel'))
        """

    @overload
    @abstractmethod
    def config(self, **kwargs: Any) -> None:
        """
        Get or set general network interface parameters. These methods allow to work
        with additional parameters beyond standard IP configuration (as dealt with by
        `ipconfig()`). These include network-specific and hardware-specific
        parameters. For setting parameters, the keyword argument
        syntax should be used, and multiple parameters can be set at once. For
        querying, a parameter name should be quoted as a string, and only one
        parameter can be queried at a time::

         # Set WiFi access point name (formally known as SSID) and WiFi channel
         ap.config(ssid='My AP', channel=11)
         # Query params one by one
         print(ap.config('ssid'))
         print(ap.config('channel'))
        """

@overload
def country() -> str: ...
@overload
def country(code: str, /) -> None: ...
@overload
def hostname() -> str: ...
@overload
def hostname(name: str, /) -> None: ...
def ipconfig(*args: Any, **kwargs: Any) -> Any:
    """
    Get or set global IP-configuration parameters.
    Supported parameters are the following (availability of a particular
    parameter depends on the port and the specific network interface):

    * ``dns`` Get/set DNS server. This method can support both, IPv4 and
      IPv6 addresses.
    * ``prefer`` (``4/6``) Specify which address type to return, if a domain
      name has both A and AAAA records. Note, that this does not clear the
      local DNS cache, so that any previously obtained addresses might not
      change.
    """
    ...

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
def phy_mode(mode: Optional[Any] = None) -> Incomplete:
    """
    Get or set the PHY mode.

    If the *mode* parameter is provided, the PHY mode will be set to this value.
    If the function is called without parameters, it returns the current PHY
    mode.

    The possible modes are defined as constants:
        * ``MODE_11B`` -- IEEE 802.11b,
        * ``MODE_11G`` -- IEEE 802.11g,
        * ``MODE_11N`` -- IEEE 802.11n.

    Availability: ESP8266.
    """
    ...

class HaLow:
    @overload
    def active(self, /) -> bool: ...
    @overload
    def active(self, is_active: bool | int, /) -> None: ...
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
