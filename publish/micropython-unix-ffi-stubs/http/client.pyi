"""
Module: 'http.client' from micropython-lib

location: unix-ffi/http.client/http/client.py
"""

import email.message

from _typeshed import Incomplete

__all__ = [
    "responses",
    "HTTPResponse",
    "HTTPConnection",
    "HTTPSConnection",
    "HTTPException",
    "NotConnected",
    "InvalidURL",
    "UnknownProtocol",
    "UnknownTransferEncoding",
    "UnimplementedFileMode",
    "IncompleteRead",
    "ImproperConnectionState",
    "CannotSendRequest",
    "CannotSendHeader",
    "ResponseNotReady",
    "BadStatusLine",
    "error",
]

responses: Incomplete

class HTTPMessage(email.message.Message):
    def getallmatchingheaders(self, name):
        """Find all header lines matching a given header name.

        Look through the list of headers and find all lines matching a given
        header name (and their continuation lines).  A list of the lines is
        returned, without interpretation.  If the header does not occur, an
        empty list is returned.  If the header occurs multiple times, all
        occurrences are returned.  Case is not important in the header name.

        """

class HTTPResponse:
    fp: Incomplete
    debuglevel: Incomplete
    _method: Incomplete
    headers: Incomplete
    version: Incomplete
    status: Incomplete
    reason: Incomplete
    chunked: Incomplete
    chunk_left: Incomplete
    length: Incomplete
    will_close: Incomplete
    def __init__(self, sock, debuglevel: int = 0, strict=..., method=None, url=None) -> None: ...
    def _read_status(self): ...
    code: Incomplete
    def begin(self) -> None: ...
    def _check_close(self): ...
    def _close_conn(self) -> None: ...
    def close(self) -> None: ...
    def flush(self) -> None: ...
    def readable(self): ...
    def isclosed(self):
        """True if the connection is closed."""
    def read(self, amt=None): ...
    def readinto(self, b): ...
    def _read_next_chunk_size(self): ...
    def _read_and_discard_trailer(self) -> None: ...
    def _readall_chunked(self): ...
    def _readinto_chunked(self, b): ...
    def _safe_read(self, amt):
        """Read the number of bytes requested, compensating for partial reads.

        Normally, we have a blocking socket, but a read() can be interrupted
        by a signal (resulting in a partial read).

        Note that we cannot distinguish between EOF and an interrupt when zero
        bytes have been read. IncompleteRead() will be raised in this
        situation.

        This function should be used when <amt> bytes "should" be present for
        reading. If the bytes are truly not available (due to EOF), then the
        IncompleteRead exception can be used to detect the problem.
        """
    def _safe_readinto(self, b):
        """Same as _safe_read, but for reading into a buffer."""
    def fileno(self): ...
    def getheader(self, name, default=None): ...
    def getheaders(self):
        """Return list of (header, value) tuples."""
    def __iter__(self): ...
    def info(self): ...
    def geturl(self): ...
    def getcode(self): ...

class HTTPConnection:
    _http_vsn: int
    _http_vsn_str: str
    response_class = HTTPResponse
    default_port = HTTP_PORT
    auto_open: int
    debuglevel: int
    timeout: Incomplete
    source_address: Incomplete
    sock: Incomplete
    _buffer: Incomplete
    __response: Incomplete
    __state: Incomplete
    _method: Incomplete
    _tunnel_host: Incomplete
    _tunnel_port: Incomplete
    _tunnel_headers: Incomplete
    def __init__(self, host, port=None, strict=..., timeout=..., source_address=None) -> None: ...
    def set_tunnel(self, host, port=None, headers=None) -> None:
        """Sets up the host and the port for the HTTP CONNECT Tunnelling.

        The headers argument should be a mapping of extra HTTP headers
        to send with the CONNECT request.
        """
    host: Incomplete
    port: Incomplete
    def _set_hostport(self, host, port) -> None: ...
    def set_debuglevel(self, level) -> None: ...
    def _tunnel(self) -> None: ...
    def connect(self) -> None:
        """Connect to the host and port specified in __init__."""
    def close(self) -> None:
        """Close the connection to the HTTP server."""
    def send(self, data) -> None:
        """Send `data' to the server.
        ``data`` can be a string object, a bytes object, an array object, a
        file-like object that supports a .read() method, or an iterable object.
        """
    def _output(self, s) -> None:
        """Add a line of output to the current request buffer.

        Assumes that the line does *not* end with \\r\\n.
        """
    def _send_output(self, message_body=None) -> None:
        """Send the currently buffered request and clear the buffer.

        Appends an extra \\r\\n to the buffer.
        A message_body may be specified, to be appended to the request.
        """
    def putrequest(self, method, url, skip_host: int = 0, skip_accept_encoding: int = 0) -> None:
        """Send a request to the server.

        `method' specifies an HTTP request method, e.g. 'GET'.
        `url' specifies the object being requested, e.g. '/index.html'.
        `skip_host' if True does not add automatically a 'Host:' header
        `skip_accept_encoding' if True does not add automatically an
           'Accept-Encoding:' header
        """
    def putheader(self, header, *values) -> None:
        """Send a request header line to the server.

        For example: h.putheader('Accept', 'text/html')
        """
    def endheaders(self, message_body=None) -> None:
        """Indicate that the last header line has been sent to the server.

        This method sends the request to the server.  The optional message_body
        argument can be used to pass a message body associated with the
        request.  The message body will be sent in the same packet as the
        message headers if it is a string, otherwise it is sent as a separate
        packet.
        """
    def request(self, method, url, body=None, headers={}) -> None:
        """Send a complete request to the server."""
    def _set_content_length(self, body) -> None: ...
    def _send_request(self, method, url, body, headers) -> None: ...
    def getresponse(self):
        """Get the response from the server.

        If the HTTPConnection is in the correct state, returns an
        instance of HTTPResponse or of whatever object is returned by
        class the response_class variable.

        If a request has not been sent or if a previous response has
        not be handled, ResponseNotReady is raised.  If the HTTP
        response indicates that the connection should be closed, then
        it will be closed before the response is returned.  When the
        connection is closed, the underlying socket is closed.
        """

class HTTPSConnection(HTTPConnection):
    """This class allows communication via SSL."""

    default_port = HTTPS_PORT
    key_file: Incomplete
    cert_file: Incomplete
    _context: Incomplete
    _check_hostname: Incomplete
    def __init__(
        self,
        host,
        port=None,
        key_file=None,
        cert_file=None,
        strict=...,
        timeout=...,
        source_address=None,
        *,
        context=None,
        check_hostname=None,
    ) -> None: ...
    sock: Incomplete
    def connect(self) -> None:
        """Connect to a host on a given (SSL) port."""

class HTTPException(Exception): ...
class NotConnected(HTTPException): ...
class InvalidURL(HTTPException): ...

class UnknownProtocol(HTTPException):
    args: Incomplete
    version: Incomplete
    def __init__(self, version) -> None: ...

class UnknownTransferEncoding(HTTPException): ...
class UnimplementedFileMode(HTTPException): ...

class IncompleteRead(HTTPException):
    args: Incomplete
    partial: Incomplete
    expected: Incomplete
    def __init__(self, partial, expected=None) -> None: ...
    def __repr__(self) -> str: ...
    def __str__(self) -> str: ...

class ImproperConnectionState(HTTPException): ...
class CannotSendRequest(ImproperConnectionState): ...
class CannotSendHeader(ImproperConnectionState): ...
class ResponseNotReady(ImproperConnectionState): ...

class BadStatusLine(HTTPException):
    args: Incomplete
    line: Incomplete
    def __init__(self, line) -> None: ...

class LineTooLong(HTTPException):
    def __init__(self, line_type) -> None: ...

error = HTTPException
