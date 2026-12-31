import bluetooth
from typing_extensions import assert_type

ble = bluetooth.BLE()
value_handle = 12

ble.irq(lambda event, data: ble.gatts_notify(data[0], value_handle))
ble.irq(None)
ble.gap_connect(None)

written: int = ble.gatts_write(value_handle, b"\x64")
assert_type(written, int)
