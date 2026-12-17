# mypy: disable-error-code="call-arg"
import ssl

from typing_extensions import assert_type, get_type_hints

a = ssl.CERT_NONE
b = ssl.CERT_OPTIONAL
c = ssl.CERT_REQUIRED

# valid
ctx = ssl.SSLContext(protocol=ssl.PROTOCOL_TLS_SERVER) # mypy

