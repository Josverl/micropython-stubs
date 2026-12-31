from typing_extensions import LiteralString, assert_type

PING_MSG = b"ping"
channel = 5

check = PING_MSG + b"x"
check = PING_MSG + bytes([channel])

channels: list[int] = [channel]
assert_type(next(iter(channels)), int)
assert_type(channels.copy(), list[int])
assert_type(bytes(channels), bytes)
bytes([1.5])  # type: ignore

username = b"foo"
password = b"secret"

assert_type(b"{}:{}".format(username, password), bytes)
assert_type("{}:{}".format(username, password), str)
assert_type("{}:{}".format("foo", "secret"), LiteralString)
