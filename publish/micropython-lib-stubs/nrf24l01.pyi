"""
Module: 'nrf24l01' from micropython-lib

location: micropython/drivers/radio/nrf24l01/nrf24l01.py
"""

from _typeshed import Incomplete
from micropython import const as const

CONFIG: int
EN_RXADDR: int
SETUP_AW: int
SETUP_RETR: int
RF_CH: int
RF_SETUP: int
STATUS: int
RX_ADDR_P0: int
TX_ADDR: int
RX_PW_P0: int
FIFO_STATUS: int
DYNPD: int
EN_CRC: int
CRCO: int
PWR_UP: int
PRIM_RX: int
POWER_0: int
POWER_1: int
POWER_2: int
POWER_3: int
SPEED_1M: int
SPEED_2M: int
SPEED_250K: int
RX_DR: int
TX_DS: int
MAX_RT: int
RX_EMPTY: int
R_RX_PL_WID: int
R_RX_PAYLOAD: int
W_TX_PAYLOAD: int
FLUSH_TX: int
FLUSH_RX: int
NOP: int

class NRF24L01:
    buf: Incomplete
    spi: Incomplete
    cs: Incomplete
    ce: Incomplete
    payload_size: Incomplete
    pipe0_read_addr: Incomplete
    def __init__(self, spi, cs, ce, channel: int = 46, payload_size: int = 16) -> None: ...
    def init_spi(self, baudrate) -> None: ...
    def reg_read(self, reg): ...
    def reg_write_bytes(self, reg, buf): ...
    def reg_write(self, reg, value): ...
    def read_status(self): ...
    def flush_rx(self) -> None: ...
    def flush_tx(self) -> None: ...
    def set_power_speed(self, power, speed) -> None: ...
    def set_crc(self, length) -> None: ...
    def set_channel(self, channel) -> None: ...
    def open_tx_pipe(self, address) -> None: ...
    def open_rx_pipe(self, pipe_id, address) -> None: ...
    def start_listening(self) -> None: ...
    def stop_listening(self) -> None: ...
    def any(self): ...
    def recv(self): ...
    def send(self, buf, timeout: int = 500) -> None: ...
    def send_start(self, buf) -> None: ...
    def send_done(self): ...
