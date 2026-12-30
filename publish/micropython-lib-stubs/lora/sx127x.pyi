"""
Module: 'lora.sx127x' from micropython-lib

location: micropython/lora/lora-sx127x/lora/sx127x.py
"""

from _typeshed import Incomplete

from .async_modem import AsyncModem as AsyncModem
from .modem import BaseModem as BaseModem
from .modem import ConfigError as ConfigError
from .modem import RxPacket as RxPacket
from .modem import _clamp as _clamp
from .modem import _flag as _flag
from .sync_modem import SyncModem as SyncModem

_DEBUG: bool
_WRITE_REG_BIT: Incomplete
_REG_FIFO: int
_REG_OPMODE: int
_OPMODE_LONGRANGEMODE_LORA: Incomplete
_OPMODE_LONGRANGEMODE_FSK_OOK: int
_OPMODE_MODE_MASK: int
_OPMODE_MODE_SLEEP: int
_OPMODE_MODE_STDBY: int
_OPMODE_MODE_FSTX: int
_OPMODE_MODE_TX: int
_OPMODE_MODE_FSRX: int
_OPMODE_MODE_RX_CONTINUOUS: int
_OPMODE_MODE_RX_SINGLE: int
_OPMODE_MODE_CAD: int
_REG_FR_MSB: int
_REG_FR_MID: int
_REG_FR_LSB: int
_REG_PA_CONFIG: int
_PA_CONFIG_PASELECT_PA_BOOST_PIN: Incomplete
_PA_CONFIG_PASELECT_RFO_PIN: int
_PA_CONFIG_MAXPOWER_SHIFT: int
_PA_CONFIG_MAXPOWER_MASK: int
_PA_CONFIG_OUTPUTPOWER_SHIFT: int
_PA_CONFIG_OUTPUTPOWER_MASK: int
_REG_PA_RAMP: int
_PA_RAMP_MASK: int
_REG_LNA: int
_LNA_GAIN_MASK: int
_LNA_GAIN_SHIFT: int
_LNA_BOOST_HF_MASK: int
_LNA_BOOST_HF_SHIFT: int
_REG_FIFO_ADDR_PTR: int
_REG_FIFO_TX_BASE_ADDR: int
_REG_FIFO_RX_BASE_ADDR: int
_REG_FIFO_RX_CURRENT_ADDR: int
_REG_IRQ_FLAGS_MASK: int
_REG_IRQ_FLAGS: int
_IRQ_RX_TIMEOUT: Incomplete
_IRQ_RX_DONE: Incomplete
_IRQ_PAYLOAD_CRC_ERROR: Incomplete
_IRQ_VALID_HEADER: Incomplete
_IRQ_TX_DONE: Incomplete
_IRQ_CAD_DONE: Incomplete
_IRQ_FHSS_CHANGE_CHANNEL: Incomplete
_IRQ_CAD_DETECTED: Incomplete
_REG_RX_NB_BYTES: int
_REG_RX_HEADER_CNT_VALUE_MSB: int
_REG_RX_HEADER_CNT_VALUE_LSB: int
_REG_RX_PACKET_CNT_VALUE_MSB: int
_REG_RX_PACKET_CNT_VALUE_LSB: int
_REG_MODEM_STAT: int
_MODEM_STAT_RX_CODING_RATE_MASK: int
_MODEM_STAT_RX_CODING_RATE_SHIFT: int
_MODEM_STAT_MODEM_CLEAR: Incomplete
_MODEM_STAT_HEADER_INFO_VALID: Incomplete
_MODEM_STAT_RX_ONGOING: Incomplete
_MODEM_STAT_SIGNAL_SYNC: Incomplete
_MODEM_STAT_SIGNAL_DET: Incomplete
_REG_PKT_SNR_VAL: int
_REG_PKT_RSSI_VAL: int
_REG_RSSI_VAL: int
_REG_HOP_CHANNEL: int
_HOP_CHANNEL_PLL_TIMEOUT: Incomplete
_HOP_CHANNEL_CRC_ON_PAYLOAD: Incomplete
_HOP_CHANNEL_FHSS_PRESENT_CHANNEL_MASK: int
_REG_MODEM_CONFIG1: int
_MODEM_CONFIG1_BW_MASK: int
_MODEM_CONFIG1_BW_SHIFT: int
_MODEM_CONFIG1_BW7_8: int
_MODEM_CONFIG1_BW10_4: int
_MODEM_CONFIG1_BW15_6: int
_MODEM_CONFIG1_BW20_8: int
_MODEM_CONFIG1_BW31_25: int
_MODEM_CONFIG1_BW41_7: int
_MODEM_CONFIG1_BW62_5: int
_MODEM_CONFIG1_BW125: int
_MODEM_CONFIG1_BW250: int
_MODEM_CONFIG1_BW500: int
_MODEM_CONFIG1_CODING_RATE_MASK: int
_MODEM_CONFIG1_CODING_RATE_SHIFT: int
_MODEM_CONFIG1_CODING_RATE_45: int
_MODEM_CONFIG1_CODING_RATE_46: int
_MODEM_CONFIG1_CODING_RATE_47: int
_MODEM_CONFIG1_CODING_RATE_48: int
_MODEM_CONFIG1_IMPLICIT_HEADER_MODE_ON: Incomplete
_REG_MODEM_CONFIG2: int
_MODEM_CONFIG2_SF_MASK: int
_MODEM_CONFIG2_SF_SHIFT: int
_MODEM_CONFIG2_SF_MIN: int
_MODEM_CONFIG2_SF_MAX: int
_MODEM_CONFIG2_TX_CONTINUOUS: Incomplete
_MODEM_CONFIG2_RX_PAYLOAD_CRC_ON: Incomplete
_MODEM_CONFIG2_SYMB_TIMEOUT_MSB_MASK: int
_REG_SYMB_TIMEOUT_LSB: int
_REG_PREAMBLE_LEN_MSB: int
_REG_PREAMBLE_LEN_LSB: int
_REG_PAYLOAD_LEN: int
_REG_MAX_PAYLOAD_LEN: int
_REG_HOP_PERIOD: int
_REG_FIFO_TXBYTE_ADDR: int
_REG_MODEM_CONFIG3: int
_MODEM_CONFIG3_AGC_ON: Incomplete
_MODEM_CONFIG3_LOW_DATA_RATE_OPTIMIZE: Incomplete
_REG_DETECT_OPTIMIZE: int
_DETECT_OPTIMIZE_AUTOMATIC_IF_ON: Incomplete
_DETECT_OPTIMIZE_MASK: int
_DETECT_OPTIMIZE_SF6: int
_DETECT_OPTIMIZE_OTHER: int
_REG_INVERT_IQ: int
_INVERT_IQ_RX: Incomplete
_INVERT_IQ_TX_OFF: Incomplete
_REG_DETECTION_THRESHOLD: int
_DETECTION_THRESHOLD_SF6: int
_DETECTION_THRESHOLD_OTHER: int
_REG_SYNC_WORD: int
_REG_FSKOOK_IMAGE_CAL: int
_IMAGE_CAL_START: Incomplete
_IMAGE_CAL_RUNNING: Incomplete
_IMAGE_CAL_AUTO: Incomplete
_REG_INVERT_IQ2: int
_INVERT_IQ2_ON: int
_INVERT_IQ2_OFF: int
_REG_DIO_MAPPING1: int
_DIO0_MAPPING_MASK: int
_DIO0_MAPPING_SHIFT: int
_DIO1_MAPPING_MASK: int
_DIO1_MAPPING_SHIFT: int
_DIO2_MAPPING_MASK: int
_DIO2_MAPPING_SHIFT: int
_DIO3_MAPPING_MASK: int
_DIO3_MAPPING_SHIFT: int
_REG_DIO_MAPPING2: int
_DIO4_MAPPING_MASK: int
_DIO4_MAPPING_SHIFT: int
_DIO5_MAPPING_MASK: int
_DIO5_MAPPING_SHIFT: int
_REG_PA_DAC: int
_PA_DAC_DEFAULT_VALUE: int
_PA_DAC_HIGH_POWER_20DBM: int
_REG_VERSION: int
_IRQ_DRIVER_RX_MASK: Incomplete

class _SX127x(BaseModem):
    _IRQ_RX_COMPLETE = _IRQ_RX_DONE | _IRQ_RX_TIMEOUT
    _IRQ_TX_COMPLETE = _IRQ_TX_DONE
    _buf1: Incomplete
    _buf2: Incomplete
    _spi: Incomplete
    _cs: Incomplete
    _dio0: Incomplete
    _dio1: Incomplete
    _pa_boost: bool
    def __init__(self, spi, cs, dio0=None, dio1=None, reset=None, lora_cfg=None, ant_sw=None) -> None: ...
    _rf_freq_hz: Incomplete
    _coding_rate: Incomplete
    _implicit_header: Incomplete
    _crc_en: Incomplete
    _preamble_len: Incomplete
    def configure(self, lora_cfg) -> None: ...
    def _reg_write(self, reg, value) -> None: ...
    def _reg_update(self, reg, update_mask, new_value): ...
    def _reg_read(self, reg): ...
    def _reg_readinto(self, reg, buf) -> None: ...
    def _get_mode(self): ...
    def _set_mode(self, mode, lora_en: bool = True): ...
    def _set_invert_iq2(self, val) -> None: ...
    def _standby(self) -> None: ...
    def sleep(self) -> None: ...
    def is_idle(self): ...
    def calibrate_image(self) -> None: ...
    def calibrate(self) -> None: ...
    def start_recv(self, timeout_ms=None, continuous: bool = False, rx_length: int = 255): ...
    def _rx_flags_success(self, flags): ...
    def _get_irq(self): ...
    def _clear_irq(self, to_clear: int = 255): ...
    def _read_packet(self, rx_packet, flags): ...
    _last_irq: Incomplete
    def prepare_send(self, packet) -> None: ...
    _tx: bool
    def start_send(self): ...
    def _irq_flag_tx_done(self): ...

class SX1276(_SX127x, SyncModem): ...

SX1277 = SX1276
SX1278 = SX1276
SX1279 = SX1276

class AsyncSX1276(_SX127x, AsyncModem): ...

AsyncSX1277 = AsyncSX1276
AsyncSX1278 = AsyncSX1276
AsyncSX1279 = AsyncSX1276
