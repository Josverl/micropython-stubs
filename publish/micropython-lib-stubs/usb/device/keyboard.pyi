"""
Module: 'usb.device.keyboard' from micropython-lib

location: micropython/usb/usb-device-keyboard/usb/device/keyboard.py
"""

from _typeshed import Incomplete

from usb.device.hid import HIDInterface as HIDInterface

_INTERFACE_PROTOCOL_KEYBOARD: int
_KEY_ARRAY_LEN: int
_KEY_REPORT_LEN: Incomplete

class KeyboardInterface(HIDInterface):
    _key_reports: Incomplete
    numlock: bool
    def __init__(self) -> None: ...
    def on_set_report(self, report_data, _report_id, _report_type) -> None: ...
    def on_led_update(self, led_mask) -> None: ...
    def send_keys(self, down_keys, timeout_ms: int = 100): ...

_KEYBOARD_REPORT_DESC: bytes

class KeyCode:
    A: int
    B: int
    C: int
    D: int
    E: int
    F: int
    G: int
    H: int
    I: int
    J: int
    K: int
    L: int
    M: int
    N: int
    O: int
    P: int
    Q: int
    R: int
    S: int
    T: int
    U: int
    V: int
    W: int
    X: int
    Y: int
    Z: int
    N1: int
    N2: int
    N3: int
    N4: int
    N5: int
    N6: int
    N7: int
    N8: int
    N9: int
    N0: int
    ENTER: int
    ESCAPE: int
    BACKSPACE: int
    TAB: int
    SPACE: int
    MINUS: int
    EQUAL: int
    OPEN_BRACKET: int
    CLOSE_BRACKET: int
    BACKSLASH: int
    HASH: int
    SEMICOLON: int
    QUOTE: int
    GRAVE: int
    COMMA: int
    DOT: int
    SLASH: int
    CAPS_LOCK: int
    F1: int
    F2: int
    F3: int
    F4: int
    F5: int
    F6: int
    F7: int
    F8: int
    F9: int
    F10: int
    F11: int
    F12: int
    PRINTSCREEN: int
    SCROLL_LOCK: int
    PAUSE: int
    INSERT: int
    HOME: int
    PAGEUP: int
    DELETE: int
    END: int
    PAGEDOWN: int
    RIGHT: int
    LEFT: int
    DOWN: int
    UP: int
    KP_NUM_LOCK: int
    KP_DIVIDE: int
    KP_AT: int
    KP_MULTIPLY: int
    KP_MINUS: int
    KP_PLUS: int
    KP_ENTER: int
    KP_1: int
    KP_2: int
    KP_3: int
    KP_4: int
    KP_5: int
    KP_6: int
    KP_7: int
    KP_8: int
    KP_9: int
    KP_0: int
    LEFT_CTRL: int
    LEFT_SHIFT: int
    LEFT_ALT: int
    LEFT_UI: int
    RIGHT_CTRL: int
    RIGHT_SHIFT: int
    RIGHT_ALT: int
    RIGHT_UI: int

class LEDCode:
    NUM_LOCK: int
    CAPS_LOCK: int
    SCROLL_LOCK: int
    COMPOSE: int
    KANA: int
