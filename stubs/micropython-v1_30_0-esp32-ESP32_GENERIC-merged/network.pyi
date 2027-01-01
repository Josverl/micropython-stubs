"""
Network configuration.

MicroPython module: https://docs.micropython.org/en/v1.30.0/library/network.html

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
    s.send(b'GET / HTTP/1.1

Host: micropython.org



')
    data = s.recv(1000)
    s.close()

---
Module: 'network' on micropython-v1.30.0-esp32-ESP32_GENERIC
"""

# MCU: {'variant': '', 'build': '', 'arch': 'xtensawin', 'port': 'esp32', 'board': 'ESP32_GENERIC', 'board_id': 'ESP32_GENERIC', 'mpy': 'v6.3', 'ver': '1.30.0', 'family': 'micropython', 'cpu': 'ESP32', 'version': '1.30.0'}
# Stubber: v1.30.2
from __future__ import annotations

from abc import abstractmethod
from typing import Any, Callable, Final, List, Literal, Optional, Protocol, Sequence, Tuple, overload

from _mpy_shed import mp_available
from _typeshed import Incomplete, ReadableBuffer, WriteableBuffer
from machine import SPI, Pin
from typing_extensions import Awaitable, TypeAlias, TypeVar

PHY_LAN8670: Final[int] = 7
STAT_NO_AP_FOUND_W_COMPATIBLE_SECURITY: Final[int] = 210
PHY_KSZ8851SNL: Final[int] = 100
PHY_RTL8201: Final[int] = 3
PHY_LAN8710: Final[int] = 0
PHY_LAN8720: Final[int] = 1
PHY_DP83848: Final[int] = 4
PHY_KSZ8081: Final[int] = 6
PHY_DM9051: Final[int] = 101
PHY_KSZ8041: Final[int] = 5
PHY_GENERIC: Final[int] = 8
PHY_IP101: Final[int] = 2
STAT_IDLE: Final[int] = 1000
PHY_W5500: Final[int] = 102
STAT_HANDSHAKE_TIMEOUT: Final[int] = 204
STAT_NO_AP_FOUND_IN_RSSI_THRESHOLD: Final[int] = 212
STAT_NO_AP_FOUND: Final[int] = 201
STAT_NO_AP_FOUND_IN_AUTHMODE_THRESHOLD: Final[int] = 211
STAT_ASSOC_FAIL: Final[int] = 203
STAT_GOT_IP: Final[int] = 1010
STAT_WRONG_PASSWORD: Final[int] = 202
STAT_CONNECT_FAIL: Final[int] = 203
STAT_BEACON_TIMEOUT: Final[int] = 200
STAT_CONNECTING: Final[int] = 1001
AUTH_WPA2_PSK: Final[int] = 3
MODE_LR: Final[int] = 8
AUTH_WPA2_ENTERPRISE: Final[int] = 5
AUTH_WPA3_PSK: Final[int] = 6
AUTH_WPA2_WPA3_PSK: Final[int] = 7
AUTH_WPA3_ENT_192: Final[int] = 10
AUTH_MAX: Final[int] = 18
AUTH_WEP: Final[int] = 1
AP_IF: Final[int] = 1
AUTH_WAPI_PSK: Final[int] = 8
AUTH_OPEN: Final[int] = 0
AUTH_OWE: Final[int] = 9
STA_IF: Final[int] = 0
AUTH_WPA_PSK: Final[int] = 2
ETH_STOPPED: Final[int] = 2
MODE_11N: Final[int] = 4
MODE_11B: Final[int] = 1
MODE_11G: Final[int] = 2
ETH_CONNECTED: Final[int] = 3
ETH_STARTED: Final[int] = 1
AUTH_WPA_WPA2_PSK: Final[int] = 4
ETH_INITIALIZED: Final[int] = 0
ETH_DISCONNECTED: Final[int] = 4
ETH_GOT_IP: Final[int] = 5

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

class LAN:
    """
    Create a LAN driver object, initialise the LAN module using the given
    PHY driver name, and return the LAN object.

    Arguments are:

      - *id* is the number of the Ethernet port, either 0 or 1.
      - *phy_type* is the name of the PHY driver. For most board the on-board PHY has to be used and
        is the default. Suitable values are port specific.
      - *phy_addr* specifies the address of the PHY interface. As with *phy_type*, the hardwired value has
        to be used for most boards and that value is the default.
      - *ref_clk_mode* specifies, whether the data clock is provided by the Ethernet controller or
        the PYH interface.
        The default value is the one that matches the board. If set to ``LAN.OUT`` or ``Pin.OUT``
        or ``True``, the clock is driven by the Ethernet controller, if set to ``LAN.IN``
        or ``Pin.IN`` or ``False``, the clock is driven by the PHY interface.

    For example, with the Seeed Arch Mix board you can  use::

      nic = LAN(0, phy_type=LAN.PHY_LAN8720, phy_addr=1, ref_clk_mode=Pin.IN)
    """

    @overload
    def __init__(self, id, *, phy_type=0, phy_addr=0, ref_clk_mode=0) -> None: ...
    @overload
    @mp_available(port="esp32")
    def __init__(
        self,
        id: int | None = None,
        *,
        phy_type: int = ...,
        phy_addr: int = ...,
        ref_clk_mode: int = ...,
        mdc: Pin | int | None = None,
        mdio: Pin | int | None = None,
        reset: Pin | int | None = None,
        power: Pin | int | None = None,
        spi: SPI | None = None,
        cs: Pin | int | None = None,
        int: Pin | int | None = None,
        ref_clk: Pin | int | None = None,
        crs_dv: Pin | int | None = None,
        rxd0: Pin | int | None = None,
        rxd1: Pin | int | None = None,
        tx_en: Pin | int | None = None,
        txd0: Pin | int | None = None,
        txd1: Pin | int | None = None,
        clk_in: Pin | int | None = None,
        clk_out: Pin | int | None = None,
    ) -> None:
        """
        ESP32: omitted pins use board defaults. phy_type and phy_addr must be
        supplied on boards without MICROPY_HW_ETH_PHY_TYPE/PHY_ADDR defaults.
        crs_dv through clk_out are ESP32-P4-specific.
        """
        ...
    @overload
    @mp_available(port="esp32")
    def __init__(
        self,
        id: int | None = None,
        *,
        phy_type: int = ...,
        phy_addr: int = ...,
        ref_clk_mode: int = ...,
        mdc: Pin | int | None = None,
        mdio: Pin | int | None = None,
        reset: Pin | int | None = None,
        power: Pin | int | None = None,
        spi: SPI | None = None,
        cs: Pin | int | None = None,
        int: Pin | int | None = None,
        ref_clk: Pin | int | None = None,
        crs_dv: Pin | int | None = None,
        rxd0: Pin | int | None = None,
        rxd1: Pin | int | None = None,
        tx_en: Pin | int | None = None,
        txd0: Pin | int | None = None,
        txd1: Pin | int | None = None,
        clk_in: Pin | int | None = None,
        clk_out: Pin | int | None = None,
    ) -> None:
        """
        ESP32: omitted pins use board defaults. phy_type and phy_addr must be
        supplied on boards without MICROPY_HW_ETH_PHY_TYPE/PHY_ADDR defaults.
        crs_dv through clk_out are ESP32-P4-specific.
        """
        ...
    @overload
    def active(self, /) -> bool:
        """
        With a parameter, it sets the interface active if *state* is true, otherwise it
        sets it inactive.
        Without a parameter, it returns the state.
        """

    @overload
    def active(self, is_active: bool | int, /) -> None:
        """
        With a parameter, it sets the interface active if *state* is true, otherwise it
        sets it inactive.
        Without a parameter, it returns the state.
        """
    def isconnected(self) -> bool:
        """
        Returns ``True`` if the physical Ethernet link is connected and up.
        Returns ``False`` otherwise.
        """
        ...
    def status(self) -> Incomplete:
        """
        Returns the LAN status.
        """
        ...
    def ifconfig(self, configtuple: Any | None = None, /) -> Tuple:
        """
        Get/set IP address, subnet mask, gateway and DNS.

        When called with no arguments, this method returns a 4-tuple with the above information.

        To set the above values, pass a 4-tuple with the required information.  For example::

         nic.ifconfig(('192.168.0.4', '255.255.255.0', '192.168.0.1', '8.8.8.8'))
        """
        ...
    def config(self, config_parameters) -> Incomplete:
        """
        Sets or gets parameters of the LAN interface. The only parameter that can be
        retrieved is the MAC address, using::

           mac = LAN.config("mac")

        The parameters that can be set are:

         - ``trace=n`` sets trace levels; suitable values are:

             - 2: trace TX
             - 4: trace RX
             - 8: full trace

         - ``low_power=bool`` sets or clears low power mode, valid values being ``False``
           or ``True``.
        """
        ...

class WLAN:
    """
    This class provides a driver for WiFi network processors.  Example usage::

        import network
        # enable station interface and connect to WiFi access point
        nic = network.WLAN(network.STA_IF)
        nic.active(True)
        nic.connect('your-ssid', 'your-password')
        # now use sockets as usual
    """

    SEC_WPA: Final[int] = 2
    SEC_WEP: Final[int] = 1
    SEC_WPA2: Final[int] = 3
    SEC_WPA_WPA2: Final[int] = 4
    SEC_OWE: Final[int] = 9
    SEC_WAPI: Final[int] = 8
    SEC_UNKNOWN: Final[int] = 17
    SEC_WPA3_ENT_192: Final[int] = 10
    SEC_WPA3_ENT: Final[int] = 14
    SEC_WPA_ENT: Final[int] = 16
    SEC_WPA2_ENT: Final[int] = 5
    SEC_WPA2_WPA3: Final[int] = 7
    SEC_WPA3: Final[int] = 6
    SEC_WPA2_WPA3_ENT: Final[int] = 15
    BANDWIDTH_80_80: Final[int] = 5
    BANDWIDTH_80: Final[int] = 3
    IF_AP: Final[int] = 1
    SEC_OPEN: Final[int] = 0
    BANDWIDTH_160: Final[int] = 4
    BANDWIDTH_40: Final[int] = 2
    BANDWIDTH_20: Final[int] = 1
    """\
    WLAN.BANDWIDTH_40
    WLAN.BANDWIDTH_80
    WLAN.BANDWIDTH_160
    WLAN.BANDWIDTH_80_80
    
    Allowed values for the ``WLAN.config(bandwidth=...)`` network interface parameter:
    
    * ``BANDWIDTH_20``: specifies a 20MHz wide WiFi channel when in STA and AP mode
    * ``BANDWIDTH_40``: specifies a 40MHz wide WiFi channel when in STA and AP mode
    * ``BANDWIDTH_80``: specifies a 80MHz wide WiFi channel when in AP mode, may not
    be available on all ESP32 models
    * ``BANDWIDTH_160``: specifies a 160MHz wide WiFi channel when in AP mode, may not
    be available on all ESP32 models
    * ``BANDWIDTH_80_80``: specifies a multi-antenna 80MHz + 80MHz wide WiFi channel
    setup when in AP mode, may not be available on all ESP32 models.
    
    When in STA mode, bandwidth can only be changed when the adapter is not connected to a
    network.  In AP mode it can be changed at any time.
    """
    PROTOCOL_LR: Final[int] = 8
    """\
    This value corresponds to the `Espressif proprietary "long-range" mode`_,
    which is not compatible with standard Wi-Fi devices. By setting this
    protocol it's possible for an ESP32 STA in long-range mode to connect to
    an ESP32 AP in long-range mode, or to use `ESP-NOW long range modes
    <espnow-long-range>`.
    
    This mode can be bitwise ORed with some standard 802.11 protocol bits
    (including `WLAN.PROTOCOL_DEFAULT`) in order to support a mix of standard
    Wi-Fi modes as well as LR mode, consult the `Espressif long-range
    documentation`_ for more details.
    
    Long range mode is not supported on ESP32-C2.
    """
    PROTOCOL_DEFAULT: Final[int] = 7
    """\
    A bitmap representing all of the default 802.11 Wi-Fi modes supported by
    the chip. Consult `ESP-IDF Wi-Fi Protocols`_ documentation for details.
    """
    SEC_DPP: Final[int] = 13
    IF_STA: Final[int] = 0
    PM_NONE: Final[int] = 0
    PM_POWERSAVE: Final[int] = 2
    PM_PERFORMANCE: Final[int] = 1
    """\
    WLAN.PM_POWERSAVE
    WLAN.PM_NONE
    
    Allowed values for the ``WLAN.config(pm=...)`` network interface parameter:
    
    * ``PM_PERFORMANCE``: enable WiFi power management to balance power
    savings and WiFi performance
    * ``PM_POWERSAVE``: enable WiFi power management with additional power
    savings and reduced WiFi performance
    * ``PM_NONE``: disable wifi power management
    """
    EAP_NONE: Incomplete
    EAP_PWD: Incomplete
    EAP_PEAP: Incomplete
    EAP_TTLS: Incomplete
    EAP_TLS: Incomplete
    EAP_TTLS_PHASE2_EAP: Incomplete
    SEC_WPA3_EXT_PSK: int
    SEC_WPA3_EXT_PSK_MIXED_MODE: int
    EAP_TTLS_PHASE2_MSCHAPV2: int
    EAP_TTLS_PHASE2_MSCHAP: int
    EAP_TTLS_PHASE2_PAP: int
    EAP_TTLS_PHASE2_CHAP: int
    BAND_MODE_AUTO: int
    BAND_MODE_2G_ONLY: int
    BAND_MODE_5G_ONLY: int
    def disconnect(self) -> None:
        """
        Disconnect from the currently connected wireless network.
        """
        ...

    @overload
    def ifconfig(self) -> tuple[str, str, str, str]:
        """
        Get/set IP-level network interface parameters: IP address, subnet mask,
        gateway and DNS server. When called with no arguments, this method returns
        a 4-tuple with the above information. To set the above values, pass a
        4-tuple with the required information.  For example::

         nic.ifconfig(('192.168.0.4', '255.255.255.0', '192.168.0.1', '8.8.8.8'))
        """

    @overload
    def ifconfig(self, ip_mask_gateway_dns: tuple[str, str, str, str], /) -> None:
        """
        Get/set IP-level network interface parameters: IP address, subnet mask,
        gateway and DNS server. When called with no arguments, this method returns
        a 4-tuple with the above information. To set the above values, pass a
        4-tuple with the required information.  For example::

         nic.ifconfig(('192.168.0.4', '255.255.255.0', '192.168.0.1', '8.8.8.8'))
        """
    def csi_read(self, result: Optional[Any] = None) -> Incomplete:
        """
        Read a CSI frame from the buffer.

        **Returns:** A list containing CSI frame data, or ``None`` if no frames are
        available.

        If the optional ``result`` argument is provided, it must be a previous list
        returned by `WLAN.csi_read()`. The list will be updated in place and
        returned again. This reduces heap churn in busy read loops by reusing the
        existing list object and, when the captured frame fits, the existing CSI
        data ``bytearray``.

        **Frame list fields (in order):**

        * **0 - rssi** (int): Received signal strength in dBm
        * **1 - channel** (int): Wi-Fi channel number
        * **2 - mac** (bytes): Source MAC address (6 bytes)
        * **3 - timestamp** (int): Timestamp in microseconds
        * **4 - local_timestamp** (int): Local timestamp from Wi-Fi hardware
        * **5 - data** (bytearray): CSI raw data (I/Q components as int8_t values)
        * **6 - rate** (int): Data rate
        * **7 - sig_mode** (int): Signal mode (legacy, HT, VHT)
        * **8 - mcs** (int): Modulation and Coding Scheme index
        * **9 - cwb** (int): Channel bandwidth
        * **10 - smoothing** (int): Smoothing applied
        * **11 - not_sounding** (int): Not sounding frame
        * **12 - aggregation** (int): Aggregation
        * **13 - stbc** (int): STBC
        * **14 - fec_coding** (int): FEC coding
        * **15 - sgi** (int): Short GI
        * **16 - noise_floor** (int): Background noise level in dBm
        * **17 - ampdu_cnt** (int): AMPDU count
        * **18 - secondary_channel** (int): Secondary channel
        * **19 - ant** (int): Antenna
        * **20 - sig_len** (int): Signal length
        * **21 - rx_state** (int): RX state

        Some metadata fields may be ``0`` on targets where ESP-IDF does not provide
        the corresponding value in the public CSI receive structure.
        """
        ...

    @overload
    def status(self) -> int:
        """
        Return the current status of the wireless connection.

        When called with no argument the return value describes the network link status.
        The possible statuses are defined as constants in the :mod:`network` module:

            * ``STAT_IDLE`` -- no connection and no activity,
            * ``STAT_CONNECTING`` -- connecting in progress,
            * ``STAT_WRONG_PASSWORD`` -- failed due to incorrect password,
            * ``STAT_NO_AP_FOUND`` -- failed because no access point replied,
            * ``STAT_CONNECT_FAIL`` -- failed due to other problems,
            * ``STAT_GOT_IP`` -- connection successful.

        When called with one argument *param* should be a string naming the status
        parameter to retrieve, and different parameters are supported depending on the
        mode the WiFi is in.

        In STA mode, passing ``'rssi'`` returns a signal strength indicator value, whose
        format varies depending on the port (this is available on all ports that support
        WiFi network interfaces, except for CC3200).

        In AP mode, passing ``'stations'`` returns a list of connected WiFi stations
        (this is available on all ports that support WiFi network interfaces, except for
        CC3200).  The format of the station information entries varies across ports,
        providing either the raw BSSID of the connected station, the IP address of the
        connected station, or both.
        """

    @overload
    def status(self, param: str, /) -> int:
        """
        Return the current status of the wireless connection.

        When called with no argument the return value describes the network link status.
        The possible statuses are defined as constants in the :mod:`network` module:

            * ``STAT_IDLE`` -- no connection and no activity,
            * ``STAT_CONNECTING`` -- connecting in progress,
            * ``STAT_WRONG_PASSWORD`` -- failed due to incorrect password,
            * ``STAT_NO_AP_FOUND`` -- failed because no access point replied,
            * ``STAT_CONNECT_FAIL`` -- failed due to other problems,
            * ``STAT_GOT_IP`` -- connection successful.

        When called with one argument *param* should be a string naming the status
        parameter to retrieve, and different parameters are supported depending on the
        mode the WiFi is in.

        In STA mode, passing ``'rssi'`` returns a signal strength indicator value, whose
        format varies depending on the port (this is available on all ports that support
        WiFi network interfaces, except for CC3200).

        In AP mode, passing ``'stations'`` returns a list of connected WiFi stations
        (this is available on all ports that support WiFi network interfaces, except for
        CC3200).  The format of the station information entries varies across ports,
        providing either the raw BSSID of the connected station, the IP address of the
        connected station, or both.
        """
    def scan(self) -> List[Tuple[bytes, bytes, int, int, int, int]]:
        """
        Scan for the available wireless networks.
        Hidden networks -- where the SSID is not broadcast -- will also be scanned
        if the WLAN interface allows it.

        Scanning is only possible on STA interface. Returns list of tuples with
        the information about WiFi access points:

            (ssid, bssid, channel, RSSI, security, hidden)

        *bssid* is hardware address of an access point, in binary form, returned as
        bytes object. You can use `binascii.hexlify()` to convert it to ASCII form.

        There are five values for security:

            * 0 -- open
            * 1 -- WEP
            * 2 -- WPA-PSK
            * 3 -- WPA2-PSK
            * 4 -- WPA/WPA2-PSK

        and two for hidden:

            * 0 -- visible
            * 1 -- hidden
        """
        ...
    def ipconfig(self, *args, **kwargs) -> Incomplete: ...
    def isconnected(self) -> bool:
        """
        In case of STA mode, returns ``True`` if connected to a WiFi access
        point and has a valid IP address.  In AP mode returns ``True`` when a
        station is connected. Returns ``False`` otherwise.
        """
        ...

    @overload
    def config(self, param: Literal["mac"], /) -> bytes: ...
    @overload
    def config(self, param: Literal["ssid"], /) -> str: ...
    @overload
    def config(self, param: Literal["channel"], /) -> int: ...
    @overload
    def config(self, param: Literal["hidden"], /) -> bool: ...
    @overload
    def config(self, param: Literal["security"], /) -> int: ...
    @overload
    def config(self, param: Literal["key"], /) -> str: ...
    @overload
    def config(self, param: Literal["hostname"], /) -> str: ...
    @overload
    def config(self, param: Literal["reconnects"], /) -> int: ...
    @overload
    def config(self, param: Literal["txpower"], /) -> int | float: ...
    @overload
    def config(self, param: Literal["pm"], /) -> int: ...
    @overload
    def config(self, param: str, /) -> Incomplete:
        """
        Get or set general network interface parameters. These methods allow to work
        with additional parameters beyond standard IP configuration (as dealt with by
        `AbstractNIC.ipconfig()`). These include network-specific and hardware-specific
        parameters. For setting parameters, keyword argument syntax should be used,
        multiple parameters can be set at once. For querying, parameters name should
        be quoted as a string, and only one parameter can be queries at time::

         # Set WiFi access point name (formally known as SSID) and WiFi channel
         ap.config(ssid='My AP', channel=11)
         # Query params one by one
         print(ap.config('ssid'))
         print(ap.config('channel'))

        Following are commonly supported parameters (availability of a specific parameter
        depends on network technology type, driver, and :term:`MicroPython port`).

        =============  ===========
        Parameter      Description
        =============  ===========
        mac            MAC address (bytes)
        ssid           WiFi access point name (string)
        channel        WiFi channel (integer). Depending on the port this may only be supported on the AP interface.
        hidden         Whether SSID is hidden (boolean)
        security       Security protocol supported (enumeration, see module constants)
        key            Access key (string)
        hostname       The hostname that will be sent to DHCP (STA interfaces) and mDNS (if supported, both STA and AP). (Deprecated, use :func:`network.hostname` instead)
        reconnects     Number of reconnect attempts to make (integer, 0=none, -1=unlimited)
        txpower        Maximum transmit power in dBm (integer or float)
        pm             WiFi Power Management setting (see below for allowed values)
        protocol       (ESP32 Only.) WiFi Low level 802.11 protocol. See `WLAN.PROTOCOL_DEFAULT`.
        bandwidth      (ESP32 Only.) WiFi channel bandwidth. See `WLAN.BANDWIDTH_20` and others.
        =============  ===========
        """

    @overload
    def config(
        self,
        *,
        mac: bytes = ...,
        ssid: str = ...,
        channel: int = ...,
        hidden: bool = ...,
        security: int = ...,
        key: str = ...,
        hostname: str = ...,
        reconnects: int = ...,
        txpower: float = ...,
        pm: int = ...,
        **kwargs: Any,
    ) -> None:
        """
        Get or set general network interface parameters. These methods allow to work
        with additional parameters beyond standard IP configuration (as dealt with by
        `AbstractNIC.ipconfig()`). These include network-specific and hardware-specific
        parameters. For setting parameters, keyword argument syntax should be used,
        multiple parameters can be set at once. For querying, parameters name should
        be quoted as a string, and only one parameter can be queries at time::

         # Set WiFi access point name (formally known as SSID) and WiFi channel
         ap.config(ssid='My AP', channel=11)
         # Query params one by one
         print(ap.config('ssid'))
         print(ap.config('channel'))

        Following are commonly supported parameters (availability of a specific parameter
        depends on network technology type, driver, and :term:`MicroPython port`).

        =============  ===========
        Parameter      Description
        =============  ===========
        mac            MAC address (bytes)
        ssid           WiFi access point name (string)
        channel        WiFi channel (integer). Depending on the port this may only be supported on the AP interface.
        hidden         Whether SSID is hidden (boolean)
        security       Security protocol supported (enumeration, see module constants)
        key            Access key (string)
        hostname       The hostname that will be sent to DHCP (STA interfaces) and mDNS (if supported, both STA and AP). (Deprecated, use :func:`network.hostname` instead)
        reconnects     Number of reconnect attempts to make (integer, 0=none, -1=unlimited)
        txpower        Maximum transmit power in dBm (integer or float)
        pm             WiFi Power Management setting (see below for allowed values)
        protocol       (ESP32 Only.) WiFi Low level 802.11 protocol. See `WLAN.PROTOCOL_DEFAULT`.
        bandwidth      (ESP32 Only.) WiFi channel bandwidth. See `WLAN.BANDWIDTH_20` and others.
        =============  ===========
        """

    @overload
    def connect(
        self,
        ssid: str | None = None,
        password: str | None = None,
        /,
        *,
        bssid: bytes | None = None,
    ) -> None:
        """
        Connect to the specified wireless network, using the specified key.
        If *bssid* is given then the connection will be restricted to the
        access-point with that MAC address (the *ssid* must also be specified
        in this case).
        """
        ...

    @overload
    @mp_available(port="esp32", macro="MICROPY_PY_NETWORK_WPA_ENTERPRISE")
    def connect(
        self,
        ssid: str | bytes | None = None,
        key: str | bytes | None = None,
        /,
        *,
        bssid: bytes | None = None,
        min_sec: int = ...,
        eap_method: int = ...,
        username: str | bytes | None = None,
        password: str | bytes | None = None,
        identity: str | bytes | None = None,
        ca_cert: str | bytes | None = None,
        ttls_phase2_method: int = ...,
        pmf_req: bool = False,
        band_mode: int = ...,
        client_cert: str | bytes | None = None,
        private_key: str | bytes | None = None,
        private_key_password: str | bytes | None = None,
        disable_time_check: bool = False,
    ) -> None:
        """
        ESP32 WPA Enterprise connection. The second positional argument is the
        personal-mode key, not the keyword-only Enterprise password.
        band_mode requires 5 GHz support. client_cert, private_key,
        private_key_password and disable_time_check require experimental EAP-TLS.
        """
        ...

    @overload
    @mp_available(port="esp32", macro="MICROPY_PY_NETWORK_WPA_ENTERPRISE")
    def connect(
        self,
        ssid: str | bytes | None = None,
        key: str | bytes | None = None,
        /,
        *,
        bssid: bytes | None = None,
        min_sec: int = ...,
        eap_method: int = ...,
        username: str | bytes | None = None,
        password: str | bytes | None = None,
        identity: str | bytes | None = None,
        ca_cert: str | bytes | None = None,
        ttls_phase2_method: int = ...,
        pmf_req: bool = False,
        band_mode: int = ...,
        client_cert: str | bytes | None = None,
        private_key: str | bytes | None = None,
        private_key_password: str | bytes | None = None,
        disable_time_check: bool = False,
    ) -> None:
        """
        ESP32 WPA Enterprise connection. The second positional argument is the
        personal-mode key, not the keyword-only Enterprise password.
        band_mode requires 5 GHz support. client_cert, private_key,
        private_key_password and disable_time_check require experimental EAP-TLS.
        """
        ...

    @overload
    @mp_available(port="esp32", macro="MICROPY_PY_NETWORK_WPA_ENTERPRISE")
    def connect(
        self,
        ssid: str | bytes | None = None,
        key: str | bytes | None = None,
        /,
        *,
        bssid: bytes | None = None,
        min_sec: int = ...,
        eap_method: int = ...,
        username: str | bytes | None = None,
        password: str | bytes | None = None,
        identity: str | bytes | None = None,
        ca_cert: str | bytes | None = None,
        ttls_phase2_method: int = ...,
        pmf_req: bool = False,
        band_mode: int = ...,
        client_cert: str | bytes | None = None,
        private_key: str | bytes | None = None,
        private_key_password: str | bytes | None = None,
        disable_time_check: bool = False,
    ) -> None:
        """
        ESP32 WPA Enterprise connection. The second positional argument is the
        personal-mode key, not the keyword-only Enterprise password.
        band_mode requires 5 GHz support. client_cert, private_key,
        private_key_password and disable_time_check require experimental EAP-TLS.
        """
        ...

    @overload
    @mp_available(port="esp32", macro="MICROPY_PY_NETWORK_WPA_ENTERPRISE")
    def connect(
        self,
        ssid: str | bytes | None = None,
        key: str | bytes | None = None,
        /,
        *,
        bssid: bytes | None = None,
        min_sec: int = ...,
        eap_method: int = ...,
        username: str | bytes | None = None,
        password: str | bytes | None = None,
        identity: str | bytes | None = None,
        ca_cert: str | bytes | None = None,
        ttls_phase2_method: int = ...,
        pmf_req: bool = False,
        band_mode: int = ...,
        client_cert: str | bytes | None = None,
        private_key: str | bytes | None = None,
        private_key_password: str | bytes | None = None,
        disable_time_check: bool = False,
    ) -> None:
        """
        ESP32 WPA Enterprise connection. The second positional argument is the
        personal-mode key, not the keyword-only Enterprise password.
        band_mode requires 5 GHz support. client_cert, private_key,
        private_key_password and disable_time_check require experimental EAP-TLS.
        """
        ...

    @overload
    def active(self, /) -> bool:
        """
            Activate ("up") or deactivate ("down") network interface, if boolean
            argument is passed. Otherwise, query current state if no argument is
            provided. Most other methods require the interface being active.

        ``Note:`` On ESP32 the WLAN interface will not operate correctly and will
            probably lock up the board if the system clock frequency has been changed to
            a value below 80MHz.  Whilst this limitation may have been lifted from more
            recent members of the ESP32 product line, for compatibility reasons across
            hardware variants it is suggested to keep the system clock frequency above
            80MHz if you use the WLAN interface.
        """

    @overload
    def active(self, is_active: bool | int, /) -> None:
        """
            Activate ("up") or deactivate ("down") network interface, if boolean
            argument is passed. Otherwise, query current state if no argument is
            provided. Most other methods require the interface being active.

        ``Note:`` On ESP32 the WLAN interface will not operate correctly and will
            probably lock up the board if the system clock frequency has been changed to
            a value below 80MHz.  Whilst this limitation may have been lifted from more
            recent members of the ESP32 product line, for compatibility reasons across
            hardware variants it is suggested to keep the system clock frequency above
            80MHz if you use the WLAN interface.
        """
    def csi_enable(self, buffer_size=16) -> None:
        """
        Enable CSI capture and allocate a circular buffer for received frames.

        The optional ``buffer_size`` argument sets the number of frames stored before
        new incoming frames are dropped. Larger values reduce drops at the cost of RAM. The
        exact maximum depends on the build, but it is limited by the underlying
        ringbuffer implementation to roughly 100 frames.

        Raises ``OSError`` if CSI cannot be enabled, for example if Wi-Fi is not
        active or the ESP-IDF rejects the configuration.

        Example::

           import network
           import time

           wlan = network.WLAN(network.WLAN.IF_STA)
           wlan.active(True)
           wlan.config(protocol=network.MODE_11B | network.MODE_11G | network.MODE_11N)
           wlan.config(pm=wlan.PM_NONE)
           wlan.connect("SSID", "password")

           while not wlan.isconnected():
               time.sleep_ms(100)

           wlan.csi_enable(buffer_size=32)
        """
        ...
    def csi_dropped(self) -> int:
        """
        Get the number of CSI frames dropped due to buffer overflow.
        Frames are dropped when the buffer is full and new frames arrive faster than
        they can be read. Increase ``buffer_size`` in ``csi_enable()`` to reduce
        drops.
        """
        ...
    def csi_available(self) -> int:
        """
        Get the number of CSI frames available in the buffer.
        """
        ...
    def csi_disable(self) -> None:
        """
        Disable CSI capture and clean up resources.
        """
        ...
    def __init__(self, interface_id: int = ..., /) -> None:
        """
        Create a WLAN network interface object. Supported interfaces are
        ``network.STA_IF`` (station aka client, connects to upstream WiFi access
        points) and ``network.AP_IF`` (access point, allows other WiFi clients to
        connect). Availability of the methods below depends on interface type.
        For example, only STA interface may `WLAN.connect()` to an access point.
        """

class PPP:
    """
    Create a PPP driver object.

    Arguments are:

      - *stream* is any object that supports the stream protocol, but is most commonly a
        :class:`machine.UART` instance.  This stream object must have an ``irq()`` method
        and an ``IRQ_RXIDLE`` constant, for use by `PPP.connect`.
    """

    SEC_CHAP: Final[int] = 2
    """The type of connection security."""
    SEC_PAP: Final[int] = 1
    """The type of connection security."""
    SEC_NONE: Final[int] = 0
    """The type of connection security."""
    AUTH_CHAP: Final[int] = 2
    AUTH_PAP: Final[int] = 1
    AUTH_NONE: Final[int] = 0
    def ifconfig(self, configtuple: Any | None = None, /) -> Incomplete:
        """
        See `AbstractNIC.ifconfig`.
        """
        ...
    def ipconfig(self, param) -> Incomplete:
        """
        See `AbstractNIC.ipconfig`.
        """
        ...
    def isconnected(self) -> bool:
        """
        Returns ``True`` if the PPP link is connected and up.
        Returns ``False`` otherwise.
        """
        ...
    def poll(self, irq_arg: Optional[Any] = None) -> Incomplete:
        """
        Poll the underlying stream for data, and pass it up the PPP stack.
        This is called automatically if the stream is a UART with a RXIDLE interrupt,
        so it's not usually necessary to call it manually.

        The optional *irq_arg* argument is ignored, this argument exists only so this
        function is compatible with the :func:`machine.UART.irq` *handler* argument.
        """
        ...
    def status(self) -> Incomplete:
        """
        Returns the PPP status.
        """
        ...
    def disconnect(self) -> Incomplete:
        """
        Terminate the connection.  This must be called to cleanly close the PPP connection.
        """
        ...
    def active(self, *args, **kwargs) -> Incomplete: ...
    def config(self, config_parameters) -> Incomplete:
        """
        Sets or gets parameters of the PPP interface. The only parameter that can be
        retrieved and set is the underlying stream, using::

           stream = PPP.config("stream")
           PPP.config(stream=stream)
        """
        ...
    def connect(self, security=SEC_NONE, user=None, key=None) -> Incomplete:
        """
        Initiate a PPP connection with the given parameters:

          - *security* is the type of security, either ``PPP.SEC_NONE``, ``PPP.SEC_PAP``,
            or ``PPP.SEC_CHAP``.
          - *user* is an optional user name to use with the security mode.
          - *key* is an optional password to use with the security mode.

        When this method is called the underlying stream has its interrupt configured to call
        `PPP.poll` via ``stream.irq(ppp.poll, stream.IRQ_RXIDLE)``.  This makes sure the
        stream is polled, and data passed up the PPP stack, wheverver data becomes available
        on the stream.

        The connection proceeds asynchronously, in the background.
        """
        ...
    def __init__(self, stream) -> None: ...

class AbstractNIC:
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

class HaLow:
    @overload
    def active(self, /) -> bool: ...
    @overload
    def active(self, is_active: bool | int, /) -> None: ...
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

class LAN:
    @overload
    def __init__(self, id, *, phy_type=0, phy_addr=0, ref_clk_mode=0) -> None: ...
    @overload
    @mp_available(port="esp32")
    def __init__(
        self,
        id: int | None = None,
        *,
        phy_type: int = ...,
        phy_addr: int = ...,
        ref_clk_mode: int = ...,
        mdc: Pin | int | None = None,
        mdio: Pin | int | None = None,
        reset: Pin | int | None = None,
        power: Pin | int | None = None,
        spi: SPI | None = None,
        cs: Pin | int | None = None,
        int: Pin | int | None = None,
        ref_clk: Pin | int | None = None,
        crs_dv: Pin | int | None = None,
        rxd0: Pin | int | None = None,
        rxd1: Pin | int | None = None,
        tx_en: Pin | int | None = None,
        txd0: Pin | int | None = None,
        txd1: Pin | int | None = None,
        clk_in: Pin | int | None = None,
        clk_out: Pin | int | None = None,
    ) -> None:
        """
        ESP32: omitted pins use board defaults. phy_type and phy_addr must be
        supplied on boards without MICROPY_HW_ETH_PHY_TYPE/PHY_ADDR defaults.
        crs_dv through clk_out are ESP32-P4-specific.
        """
        ...
    @overload
    @mp_available(port="esp32")
    def __init__(
        self,
        id: int | None = None,
        *,
        phy_type: int = ...,
        phy_addr: int = ...,
        ref_clk_mode: int = ...,
        mdc: Pin | int | None = None,
        mdio: Pin | int | None = None,
        reset: Pin | int | None = None,
        power: Pin | int | None = None,
        spi: SPI | None = None,
        cs: Pin | int | None = None,
        int: Pin | int | None = None,
        ref_clk: Pin | int | None = None,
        crs_dv: Pin | int | None = None,
        rxd0: Pin | int | None = None,
        rxd1: Pin | int | None = None,
        tx_en: Pin | int | None = None,
        txd0: Pin | int | None = None,
        txd1: Pin | int | None = None,
        clk_in: Pin | int | None = None,
        clk_out: Pin | int | None = None,
    ) -> None:
        """
        ESP32: omitted pins use board defaults. phy_type and phy_addr must be
        supplied on boards without MICROPY_HW_ETH_PHY_TYPE/PHY_ADDR defaults.
        crs_dv through clk_out are ESP32-P4-specific.
        """
        ...
    @overload
    def active(self, /) -> bool:
        """
        With a parameter, it sets the interface active if *state* is true, otherwise it
        sets it inactive.
        Without a parameter, it returns the state.
        """

    @overload
    def active(self, is_active: bool | int, /) -> None:
        """
        With a parameter, it sets the interface active if *state* is true, otherwise it
        sets it inactive.
        Without a parameter, it returns the state.
        """

class WLANWiPy:
    @overload
    def __init__(self, id: int = 0, /):
        """
        Create a WLAN object, and optionally configure it. See `init()` for params of configuration.

        .. note::

        The ``WLAN`` constructor is special in the sense that if no arguments besides the id are given,
        it will return the already existing ``WLAN`` instance without re-configuring it. This is
        because ``WLAN`` is a system feature of the WiPy. If the already existing instance is not
        initialized it will do the same as the other constructors an will initialize it with default
        values.
        """

    @overload
    def __init__(
        self,
        id: int,
        /,
        *,
        mode: int,
        ssid: str,
        auth: tuple[str, str],
        channel: int,
        antenna: int,
    ):
        """
        Create a WLAN object, and optionally configure it. See `init()` for params of configuration.

        .. note::

        The ``WLAN`` constructor is special in the sense that if no arguments besides the id are given,
        it will return the already existing ``WLAN`` instance without re-configuring it. This is
        because ``WLAN`` is a system feature of the WiPy. If the already existing instance is not
        initialized it will do the same as the other constructors an will initialize it with default
        values.
        """

    @overload
    def mode(self) -> int:
        """
        Get or set the WLAN mode.
        """

    @overload
    def mode(self, mode: int, /) -> None:
        """
        Get or set the WLAN mode.
        """

    @overload
    def ssid(self) -> str:
        """
        Get or set the SSID when in AP mode.
        """

    @overload
    def ssid(self, ssid: str, /) -> None:
        """
        Get or set the SSID when in AP mode.
        """

    @overload
    def auth(self) -> int:
        """
        Get or set the authentication type when in AP mode.
        """

    @overload
    def auth(self, auth: int, /) -> None:
        """
        Get or set the authentication type when in AP mode.
        """

    @overload
    def channel(self) -> int:
        """
        Get or set the channel (only applicable in AP mode).
        """

    @overload
    def channel(self, channel: int, /) -> None:
        """
        Get or set the channel (only applicable in AP mode).
        """

    @overload
    def antenna(self) -> int:
        """
        Get or set the antenna type (external or internal).
        """

    @overload
    def antenna(self, antenna: int, /) -> None:
        """
        Get or set the antenna type (external or internal).
        """

    @overload
    def mac(self) -> bytes:
        """
        Get or set a 6-byte long bytes object with the MAC address.
        """

    @overload
    def mac(self, mac: bytes, /) -> None:
        """
        Get or set a 6-byte long bytes object with the MAC address.
        """

class LAN:
    @overload
    @mp_available(port="esp32")
    def __init__(
        self,
        id: int | None = None,
        *,
        phy_type: int = ...,
        phy_addr: int = ...,
        ref_clk_mode: int = ...,
        mdc: Pin | int | None = None,
        mdio: Pin | int | None = None,
        reset: Pin | int | None = None,
        power: Pin | int | None = None,
        spi: SPI | None = None,
        cs: Pin | int | None = None,
        int: Pin | int | None = None,
        ref_clk: Pin | int | None = None,
        crs_dv: Pin | int | None = None,
        rxd0: Pin | int | None = None,
        rxd1: Pin | int | None = None,
        tx_en: Pin | int | None = None,
        txd0: Pin | int | None = None,
        txd1: Pin | int | None = None,
        clk_in: Pin | int | None = None,
        clk_out: Pin | int | None = None,
    ) -> None:
        """
        ESP32: omitted pins use board defaults. phy_type and phy_addr must be
        supplied on boards without MICROPY_HW_ETH_PHY_TYPE/PHY_ADDR defaults.
        crs_dv through clk_out are ESP32-P4-specific.
        """
        ...
    @overload
    @mp_available(port="esp32")
    def __init__(
        self,
        id: int | None = None,
        *,
        phy_type: int = ...,
        phy_addr: int = ...,
        ref_clk_mode: int = ...,
        mdc: Pin | int | None = None,
        mdio: Pin | int | None = None,
        reset: Pin | int | None = None,
        power: Pin | int | None = None,
        spi: SPI | None = None,
        cs: Pin | int | None = None,
        int: Pin | int | None = None,
        ref_clk: Pin | int | None = None,
        crs_dv: Pin | int | None = None,
        rxd0: Pin | int | None = None,
        rxd1: Pin | int | None = None,
        tx_en: Pin | int | None = None,
        txd0: Pin | int | None = None,
        txd1: Pin | int | None = None,
        clk_in: Pin | int | None = None,
        clk_out: Pin | int | None = None,
    ) -> None:
        """
        ESP32: omitted pins use board defaults. phy_type and phy_addr must be
        supplied on boards without MICROPY_HW_ETH_PHY_TYPE/PHY_ADDR defaults.
        crs_dv through clk_out are ESP32-P4-specific.
        """
        ...
