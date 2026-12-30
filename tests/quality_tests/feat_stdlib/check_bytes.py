from typing_extensions import assert_type

PING_MSG = b"ping"
channel = 5

check = PING_MSG + b"x"
check = PING_MSG + bytes([channel])

assert_type("text".encode(), bytes)
assert_type("text".encode("ascii", "strict"), bytes)  # stubs-ignore: version<1.29.0
assert_type(b"text".decode("utf8"), str)
assert_type(bytearray(b"text").decode("utf-8", "ignore"), str)

"text".encode("latin-1")  # type: ignore # stubs-ignore: version<1.29.0
b"text".decode("UTF-8")  # type: ignore # stubs-ignore: version<1.29.0
bytearray(b"text").decode("latin-1")  # type: ignore # stubs-ignore: version<1.29.0
"text".encode(encoding="utf-8")  # type: ignore # stubs-ignore: version<1.29.0
b"text".decode(errors="ignore")  # type: ignore # stubs-ignore: version<1.29.0
bytearray(b"text").decode(encoding="ascii")  # type: ignore # stubs-ignore: version<1.29.0
