"""
A MicroPython driver for the WM8960 audio codec.

---
Module: 'wm8960' from micropython-lib

location: micropython/drivers/codec/wm8960/wm8960.py
"""

from __future__ import annotations

from typing import overload

from _typeshed import Incomplete
from micropython import const

_LINVOL: int
_RINVOL: int
_LOUT1: int
_ROUT1: int
_CLOCK1: int
_DACCTL1: int
_DACCTL2: int
_IFACE1: int
_CLOCK2: int
_IFACE2: int
_LDAC: int
_RDAC: int
_RESET: int
_3D: int
_ALC1: int
_ALC2: int
_ALC3: int
_NOISEG: int
_LADC: int
_RADC: int
_ADDCTL1: int
_POWER1: int
_POWER2: int
_ADDCTL3: int
_LINPATH: int
_RINPATH: int
_LOUTMIX: int
_ROUTMIX: int
_MONOMIX1: int
_MONOMIX2: int
_LOUT2: int
_ROUT2: int
_MONO: int
_INBMIX1: int
_INBMIX2: int
_BYPASS1: int
_BYPASS2: int
_POWER3: int
_ADDCTL4: int
_CLASSD1: int
_PLL1: int
_PLL2: int
_PLL3: int
_PLL4: int
_PLL_N_MIN_VALUE: int
_PLL_N_MAX_VALUE: int
_CLOCK2_BCLK_DIV_MASK: int
_CLOCK2_DCLK_DIV_MASK: int
_CLOCK2_DCLK_DIV_SHIFT: int
_IFACE1_FORMAT_MASK: int
_IFACE1_WL_MASK: int
_IFACE1_WL_SHIFT: int
_IFACE1_LRP_MASK: int
_IFACE1_MS_MASK: int
_IFACE1_DLRSWAP_MASK: int
_IFACE1_ALRSWAP_MASK: int
_POWER1_VREF_MASK: int
_POWER1_VREF_SHIFT: int
_POWER1_AINL_MASK: int
_POWER1_AINR_MASK: int
_POWER1_ADCL_MASK: int
_POWER1_ADCR_MASK: int
_POWER1_MICB_MASK: int
_POWER1_MICB_SHIFT: int
_POWER2_DACL_MASK: int
_POWER2_DACR_MASK: int
_POWER2_LOUT1_MASK: int
_POWER2_ROUT1_MASK: int
_POWER2_SPKL_MASK: int
_POWER2_SPKR_MASK: int
_POWER3_LMIC_MASK: int
_POWER3_RMIC_MASK: int
_POWER3_LOMIX_MASK: int
_POWER3_ROMIX_MASK: int
_DACCTL1_MONOMIX_MASK: int
_DACCTL1_MONOMIX_SHIFT: int
_DACCTL1_DACMU_MASK: int
_DACCTL1_DEEM_MASK: int
_DACCTL1_DEEM_SHIFT: int
_DACCTL2_DACSMM_MASK: int
_DACCTL2_DACMR_MASK: int
_DACCTL3_ALCSR_MASK: int
_ALC_CHANNEL_MASK: int
_ALC_CHANNEL_SHIFT: int
_ALC_MODE_MASK: int
_ALC_MODE_SHIFT: int
_ALC_GAIN_MASK: int
_ALC_GAIN_SHIFT: int
_ALC_TARGET_MASK: int
_ALC_ATTACK_MASK: int
_ALC_DECAY_MASK: int
_ALC_DECAY_SHIFT: int
_ALC_HOLD_MASK: int
_NOISEG_LEVEL_SHIFT: int
_I2C_ADDR: int
_MAX_VOLUME_ADC: int
_MAX_VOLUME_DAC: int
_MAX_VOLUME_HEADPHONE: int
_MAX_VOLUME_LINEIN: int
_MAX_VOLUME_SPEAKER: int
MODULE_ADC: int
"""ADC module in WM8960"""
MODULE_DAC: int
"""DAC module in WM8960"""
MODULE_VREF: int
"""VREF module"""
MODULE_HEADPHONE: int
"""Headphone"""
MODULE_MIC_BIAS: int
"""Mic bias"""
MODULE_MIC: int
"""Input Mic"""
MODULE_LINE_IN: int
"""Analog in PGA"""
MODULE_LINE_OUT: int
"""Line out module"""
MODULE_SPEAKER: int
"""Speaker module"""
MODULE_OMIX: int
"""Output mixer"""
MODULE_MONO_OUT: int
"""Mono mix"""
ROUTE_BYPASS: int
"""LINEIN->Headphone."""
ROUTE_PLAYBACK: int
""" I2SIN->DAC->Headphone."""
ROUTE_PLAYBACK_RECORD: int
"""I2SIN->DAC->Headphone, LINEIN->ADC->I2SOUT."""
ROUTE_RECORD: int
"""LINEIN->ADC->I2SOUT."""
INPUT_CLOSED: int
"""Input device is closed"""
INPUT_MIC1: int
"""Input as single ended mic, only use L/RINPUT1"""
INPUT_MIC2: int
"""Input as diff. mic, use L/RINPUT1 and L/RINPUT2"""
INPUT_MIC3: int
"""Input as diff. mic, use L/RINPUT1 and L/RINPUT3"""
INPUT_LINE2: int
"""Input as line input, only use L/RINPUT2"""
INPUT_LINE3: int
"""Input as line input, only use L/RINPUT3"""
SYNC_ADC: int
"""Use ADCLRC pin for ADC sync"""
SYNC_DAC: int
"""used DACLRC pin for ADC sync"""
BUS_I2S: int
"""I2S type"""
BUS_LEFT_JUSTIFIED: int
"""Left justified mode"""
BUS_RIGHT_JUSTIFIED: int
"""Right justified mode"""
BUS_PCMA: int
"""PCM A mode"""
BUS_PCMB: Incomplete
"""PCM B mode"""
SWAP_NONE: int
SWAP_INPUT: int
SWAP_OUTPUT: int
MUTE_FAST: int
MUTE_SLOW: int
ALC_OFF: int
ALC_RIGHT: int
ALC_LEFT: int
ALC_STEREO: int
ALC_MODE: int
"""ALC mode"""
ALC_LIMITER: int
"""Limiter mode"""
SYSCLK_MCLK: int
"""sysclk source from external MCLK"""
SYSCLK_PLL: int
"""sysclk source from internal PLL"""
WM8960_I2C_ADDR = const(0x1A)
"""Default I2C address"""

class Regs:
    cache: Incomplete
    value_buffer: Incomplete
    i2c: Incomplete
    i2c_address: Incomplete
    def __init__(self, i2c, i2c_address=...) -> None: ...
    def __getitem__(self, reg): ...
    def __setitem__(self, reg, value) -> None: ...

class WM8960:
    """
    Create a WM8960 driver object, initialize the device with default settings and return the
    WM8960 object.

    Only the first two arguments are mandatory. All others are optional. The arguments are:

        - *i2c* is the I2C bus object.
        - *sample_rate* is the audio sample rate. Acceptable values are 8000,
          11025, 12000, 16000, 22050, 24000, 32000, 44100, 48000, 96000, 192000
          and 384000.  Note that not every I2S hardware will support all values.
        - *bits* is the number of bits per audio word. Acceptable value are 16,
          20, 24, and 32.
        - *swap* swaps the left & right channel, if set; see below for options.
        - *route* Setting the audio path in the codec; see below for options.
        - *left_input* sets the audio source for the left input channel;
          see below for options.
        - *right_input* sets the audio source for the right input channel;
          see below for options.
        - *play_source* sets the audio target for the output audio;
          see below for options.
        - *sysclk_source* controls whether the internal master clock called
          "sysclk" is directly taken from the MCLK input or derived from it
          using an internal PLL. It is usually not required to change this.
        - *mclk_freq* sets the mclk frequency applied to the MCLK pin of the
          codec. If not set, default values are used.
        - *primary* lets the WM8960 act as primary or secondary device. The
          default setting is ``False``.  When set to ``False``,
          *sample_rate* and *bits* are controlled by the MCU.
        - *adc_sync* sets which input is used for the ADC sync signal.
          The default is using the DACLRC pin.
        - *protocol* sets the communication protocol. The default is I2S.
          See below for all options.
        - *i2c_address* sets the I2C address of the WM8960, with default ``0x1A``.

    If *mclk_freq* is not set the following default values are used:

        - sysclk_source == SYSCLK_PLL: 11.2896 MHz for sample rates of 44100,
          22050 and 11015 Hz, and 12.288 Mhz for sample rates < 48000, otherwise
          sample_rate * 256.
        - sysclk_source == SYSCLK_MCLK: sample_rate * 256.

    If the MCLK signal is applied using, for example,. a separate oscillator,
    it must be specified for proper operation.
    """

    _bit_clock_divider_table: Incomplete
    _dac_divider_table: Incomplete
    _audio_word_length_table: Incomplete
    _alc_sample_rate_table: Incomplete
    _volume_config_table: Incomplete
    _input_config_table: Incomplete
    regs: Incomplete
    sample_rate: Incomplete
    def __init__(
        self,
        i2c,
        sample_rate: int = 16000,
        bits: int = 16,
        swap=...,
        route=...,
        left_input=...,
        right_input=...,
        sysclk_source=...,
        mclk_freq=None,
        primary: bool = False,
        adc_sync=...,
        protocol=...,
        i2c_address=...,
    ) -> None: ...
    def deinit(self) -> None:
        """
        Disable all modules.
        """
        ...
    def set_internal_pll_config(self, input_mclk, output_clk) -> None: ...
    def set_master_clock(self, sysclk, sample_rate, bit_width) -> None: ...
    def set_speaker_clock(self, sysclk) -> None: ...
    def set_module(self, module, is_enabled) -> None:
        """
        Enable or disable a module, with *active* being ``False`` or ``True``.  For
        the list of module names, see the table above.

        Note that enabling ``MODULE_MONO_OUT`` is different from the `WM8960.mono`
        method.  The first enables output 3, while the `WM8960.mono` method sends a
        mono mix to the left and right output.
        """
        ...
    def enable_module(self, module) -> None:
        """
        Enable a module.  For the list of module names, see the table above.
        """
        ...
    def disable_module(self, module) -> None:
        """
        Disable a module.  For the list of module names, see the table above.
        """
        ...
    def set_data_route(self, route) -> None:
        """
        Set the audio data route.  For the parameter value/names, see the table above.
        """
        ...
    def set_left_input(self, input) -> None:
        """
        Specify the source for the left input.  The input source names are listed above.
        """
        ...
    def set_right_input(self, input) -> None:
        """
        Specify the source for the right input.  The input source names are listed above.
        """
        ...
    def set_protocol(self, protocol) -> None: ...
    def config_data_format(self, sysclk, sample_rate, bits) -> None: ...
    @overload
    def volume(self, module, volume_l: None = None, volume_r: None = None) -> tuple[int, int]: ...
    @overload
    def volume(self, module, volume_l, volume_r=None) -> None: ...
    def mute(self, enable, soft: bool = True, ramp=...) -> None:
        """
        Mute or unmute the output. If *enable* is True, the output is muted, if ``False``
        it is unmuted.

        If *soft* is set as True, muting will happen as a soft transition.  The time for
        the transition is defined by *ramp*, which is either ``MUTE_FAST`` or ``MUTE_SLOW``.
        """
        ...
    def expand_3d(self, depth: int = 0) -> None:
        """
        Enable Stereo 3D expansion.  *level* is a number between 0 and 15.
        A value of 0 disables the expansion.
        """
        ...
    def mono(self, enable) -> None:
        """
        If *active* is ``True``, a Mono mix is sent to the left and right output
        channel.  This is different from enabling the ``MODULE_MONO_MIX``, which
        enables output 3.
        """
        ...
    def alc_mode(self, channel, mode=...) -> None:
        """
        Enables or disables ALC mode.  Parameters are:

        - *channel* enables and sets the channel for ALC. The parameter values are:

            - ALC_OFF:   Switch ALC off
            - ALS_RIGHT:  Use the right input channel
            - ALC_LEFT:   Use the left input channel
            - ALC_STEREO: Use both input channels.

        - *mode* sets the ALC mode. Input values are:

            - ALC_MODE:   act as ALC
            - ALC_LIMITER: act as limiter.
        """
        ...
    def alc_gain(self, target: int = -12, max_gain: int = 30, min_gain: float = -17.25, noise_gate: int = -78) -> None:
        """
        Set the target level, highest and lowest gain levels and the noise gate as dB level.
        Permitted ranges are:

        - *target*: -22.5 to -1.5 dB
        - *max_gain*: -12 to 30 dB
        - *min_gain*: -17 to 25 dB
        - *noise_gate*: -78 to -30 dB

        Excess values are limited to the permitted ranges.  A value of -78 or less
        for *noise_gate* disables the noise gate function.
        """
        ...
    def alc_time(self, attack: int = 24, decay: int = 192, hold: int = 0) -> None:
        """
        Set the dynamic characteristic of ALC.  The times are given as millisecond
        values.  Permitted ranges are:

        - *attack*: 6 to 6140
        - *decay*: 24 to 24580
        - *hold*: 0 to 43000

        Excess values are limited within the permitted ranges.
        """
        ...
    def deemphasis(self, enable) -> None:
        """
        Enables or disables a deemphasis filter for playback, with *active* being
        ``False`` or ``True``.  This filter is applied only for sample rates of
        32000, 44100 and 48000.  For other sample rates, the filter setting
        is silently ignored.
        """
        ...
