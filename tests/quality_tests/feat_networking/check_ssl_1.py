import ssl
import socket
import tls  # stubs-ignore: version < 1.29.0

from typing_extensions import assert_type, get_type_hints

a = ssl.CERT_NONE
b = ssl.CERT_OPTIONAL
c = ssl.CERT_REQUIRED

# valid
ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)  # stubs-ignore: version < 1.29.0 and (board in ['rpi_pico_w'] or port == 'esp32')
ctx.verify_mode = ssl.CERT_NONE  # stubs-ignore: version < 1.29.0
ctx.load_cert_chain(b"cert", b"key")  # stubs-ignore: version < 1.29.0
ctx.wrap_socket(socket.socket())  # stubs-ignore: version < 1.29.0
tls_ctx = tls.SSLContext(tls.PROTOCOL_TLS_SERVER)  # stubs-ignore: version < 1.29.0
tls_ctx.verify_mode = tls.CERT_NONE  # stubs-ignore: version < 1.29.0
tls_ctx.load_cert_chain(b"cert", b"key")  # stubs-ignore: version < 1.29.0
tls_ctx.wrap_socket(socket.socket())  # stubs-ignore: version < 1.29.0

ssl.SSLContext()  # type: ignore  # stubs-ignore: version < 1.29.0
ssl.SSLContext(protocol=ssl.PROTOCOL_TLS_SERVER)  # type: ignore  # stubs-ignore: version < 1.29.0
ssl.SSLContext("client")  # type: ignore  # stubs-ignore: version < 1.29.0
ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER, ssl.PROTOCOL_TLS_CLIENT)  # type: ignore  # stubs-ignore: version < 1.29.0
tls.SSLContext()  # type: ignore  # stubs-ignore: version < 1.29.0
tls.SSLContext(protocol=tls.PROTOCOL_TLS_SERVER)  # type: ignore  # stubs-ignore: version < 1.29.0

# below should NOT be available in stubs
# test wiith ignoring the error - which will raise an error in pyright / mypy if it is not needed
not_there = ssl.create_default_context()  # type: ignore
