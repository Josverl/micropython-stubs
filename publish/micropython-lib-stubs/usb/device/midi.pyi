"""
Module: 'usb.device.midi' from micropython-lib

location: micropython/usb/usb-device-midi/usb/device/midi.py
"""

from _typeshed import Incomplete
from micropython import const as const

from .core import Buffer as Buffer
from .core import Interface as Interface

_EP_IN_FLAG: Incomplete
_INTERFACE_CLASS_AUDIO: int
_INTERFACE_SUBCLASS_AUDIO_CONTROL: int
_INTERFACE_SUBCLASS_AUDIO_MIDISTREAMING: int
_STD_DESC_AUDIO_ENDPOINT_LEN: int
_CLASS_DESC_ENDPOINT_LEN: int
_STD_DESC_ENDPOINT_TYPE: int
_JACK_TYPE_EMBEDDED: int
_JACK_TYPE_EXTERNAL: int
_JACK_IN_DESC_LEN: int
_JACK_OUT_DESC_LEN: int
_MIDI_NOTE_OFF: int
_MIDI_NOTE_ON: int
_MIDI_POLY_KEYPRESS: int
_MIDI_CONTROL_CHANGE: int
_CIN_SYS_COMMON_2BYTE: int
_CIN_SYS_COMMON_3BYTE: int
_CIN_SYSEX_START: int
_CIN_SYSEX_END_1BYTE: int
_CIN_SYSEX_END_2BYTE: int
_CIN_SYSEX_END_3BYTE: int
_CIN_NOTE_OFF: int
_CIN_NOTE_ON: int
_CIN_POLY_KEYPRESS: int
_CIN_CONTROL_CHANGE: int
_CIN_PROGRAM_CHANGE: int
_CIN_CHANNEL_PRESSURE: int
_CIN_PITCH_BEND: int
_CIN_SINGLE_BYTE: int
_EMB_IN_JACK_ID: int
_EXT_IN_JACK_ID: int
_EMB_OUT_JACK_ID: int
_EXT_OUT_JACK_ID: int

class MIDIInterface(Interface):
    ep_out: Incomplete
    ep_in: Incomplete
    _rx: Incomplete
    _tx: Incomplete
    _on_rx_schedule: bool
    def __init__(self, rxlen: int = 16, txlen: int = 16) -> None: ...
    def on_midi_event(self, cin, midi0, midi1, midi2) -> None: ...
    def on_note_on(self, channel, pitch, vel) -> None: ...
    def on_note_off(self, channel, pitch, vel) -> None: ...
    def on_control_change(self, channel, controller, value) -> None: ...
    def note_on(self, channel, pitch, vel: int = 64) -> None: ...
    def note_off(self, channel, pitch, vel: int = 64) -> None: ...
    def control_change(self, channel, controller, value) -> None: ...
    def send_event(self, cin, midi0, midi1: int = 0, midi2: int = 0): ...
    def _tx_xfer(self) -> None: ...
    def _tx_cb(self, ep, res, num_bytes) -> None: ...
    def _rx_xfer(self) -> None: ...
    def _rx_cb(self, ep, res, num_bytes) -> None: ...
    def on_open(self) -> None: ...
    def _on_rx(self, _) -> None: ...
    def desc_cfg(self, desc, itf_num, ep_num, strs) -> None: ...
    def num_itfs(self): ...
    def num_eps(self): ...

def _jack_in_desc(desc, bJackType, bJackID) -> None: ...
def _jack_out_desc(desc, bJackType, bJackID, bSourceId, bSourcePin) -> None: ...
def _audio_endpoint(desc, bEndpointAddress, emb_jack_id) -> None: ...
