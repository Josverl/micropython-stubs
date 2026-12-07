"""
Module: 'cgi' from micropython-lib

location: unix-ffi/cgi/cgi.py
"""

from _typeshed import Incomplete

__all__ = [
    "parse",
    "parse_qs",
    "parse_qsl",
    "parse_multipart",
    "parse_header",
    "MiniFieldStorage",
    "FieldStorage",
    "print_exception",
    "print_environ",
    "print_form",
    "print_directory",
    "print_arguments",
    "print_environ_usage",
    "escape",
]

log = initlog

def parse(fp=None, environ=..., keep_blank_values: int = 0, strict_parsing: int = 0):
    """Parse a query in the environment or from a file (default stdin)

    Arguments, all optional:

    fp              : file pointer; default: sys.stdin.buffer

    environ         : environment dictionary; default: os.environ

    keep_blank_values: flag indicating whether blank values in
        percent-encoded forms should be treated as blank strings.
        A true value indicates that blanks should be retained as
        blank strings.  The default false value indicates that
        blank values are to be ignored and treated as if they were
        not included.

    strict_parsing: flag indicating what to do with parsing errors.
        If false (the default), errors are silently ignored.
        If true, errors raise a ValueError exception.
    """

def parse_qs(qs, keep_blank_values: int = 0, strict_parsing: int = 0):
    """Parse a query given as a string argument."""

def parse_qsl(qs, keep_blank_values: int = 0, strict_parsing: int = 0):
    """Parse a query given as a string argument."""

def parse_multipart(fp, pdict):
    """Parse multipart input.

    Arguments:
    fp   : input file
    pdict: dictionary containing other parameters of content-type header

    Returns a dictionary just like parse_qs(): keys are the field names, each
    value is a list of values for that field.  This is easy to use but not
    much good if you are expecting megabytes to be uploaded -- in that case,
    use the FieldStorage class instead which is much more flexible.  Note
    that content-type is the raw, unparsed contents of the content-type
    header.

    XXX This does not parse nested multipart parts -- use FieldStorage for
    that.

    XXX This should really be subsumed by FieldStorage altogether -- no
    point in having two implementations of the same parsing algorithm.
    Also, FieldStorage protects itself better against certain DoS attacks
    by limiting the size of the data read in one chunk.  The API here
    does not support that kind of protection.  This also affects parse()
    since it can call parse_multipart().

    """

def parse_header(line):
    """Parse a Content-type like header.

    Return the main content-type and a dictionary of options.

    """

class MiniFieldStorage:
    """Like FieldStorage, for use when no file uploads are possible."""

    filename: Incomplete
    list: Incomplete
    type: Incomplete
    file: Incomplete
    type_options: Incomplete
    disposition: Incomplete
    disposition_options: Incomplete
    headers: Incomplete
    name: Incomplete
    value: Incomplete
    def __init__(self, name, value) -> None:
        """Constructor from field name and value."""
    def __repr__(self) -> str:
        """Return printable representation."""

class FieldStorage:
    """Store a sequence of fields, reading multipart/form-data.

    This class provides naming, typing, files stored on disk, and
    more.  At the top level, it is accessible like a dictionary, whose
    keys are the field names.  (Note: None can occur as a field name.)
    The items are either a Python list (if there's multiple values) or
    another FieldStorage or MiniFieldStorage object.  If it's a single
    object, it has the following attributes:

    name: the field name, if specified; otherwise None

    filename: the filename, if specified; otherwise None; this is the
        client side filename, *not* the file name on which it is
        stored (that's a temporary file you don't deal with)

    value: the value as a *string*; for file uploads, this
        transparently reads the file every time you request the value
        and returns *bytes*

    file: the file(-like) object from which you can read the data *as
        bytes* ; None if the data is stored a simple string

    type: the content-type, or None if not specified

    type_options: dictionary of options specified on the content-type
        line

    disposition: content-disposition, or None if not specified

    disposition_options: dictionary of corresponding options

    headers: a dictionary(-like) object (sometimes email.message.Message or a
        subclass thereof) containing *all* headers

    The class is subclassable, mostly for the purpose of overriding
    the make_file() method, which is called internally to come up with
    a file open for reading and writing.  This makes it possible to
    override the default choice of storing all files in a temporary
    directory and unlinking them as soon as they have been opened.

    """

    keep_blank_values: Incomplete
    strict_parsing: Incomplete
    qs_on_post: Incomplete
    fp: Incomplete
    encoding: Incomplete
    errors: Incomplete
    headers: Incomplete
    outerboundary: Incomplete
    bytes_read: int
    limit: Incomplete
    disposition: Incomplete
    disposition_options: Incomplete
    name: Incomplete
    filename: Incomplete
    _binary_file: Incomplete
    type: Incomplete
    type_options: Incomplete
    innerboundary: Incomplete
    length: Incomplete
    list: Incomplete
    done: int
    def __init__(
        self,
        fp=None,
        headers=None,
        outerboundary: bytes = b"",
        environ=...,
        keep_blank_values: int = 0,
        strict_parsing: int = 0,
        limit=None,
        encoding: str = "utf-8",
        errors: str = "replace",
    ) -> None:
        """Constructor.  Read multipart/* until last part.

        Arguments, all optional:

        fp              : file pointer; default: sys.stdin.buffer
            (not used when the request method is GET)
            Can be :
            1. a TextIOWrapper object
            2. an object whose read() and readline() methods return bytes

        headers         : header dictionary-like object; default:
            taken from environ as per CGI spec

        outerboundary   : terminating multipart boundary
            (for internal use only)

        environ         : environment dictionary; default: os.environ

        keep_blank_values: flag indicating whether blank values in
            percent-encoded forms should be treated as blank strings.
            A true value indicates that blanks should be retained as
            blank strings.  The default false value indicates that
            blank values are to be ignored and treated as if they were
            not included.

        strict_parsing: flag indicating what to do with parsing errors.
            If false (the default), errors are silently ignored.
            If true, errors raise a ValueError exception.

        limit : used internally to read parts of multipart/form-data forms,
            to exit from the reading loop when reached. It is the difference
            between the form content-length and the number of bytes already
            read

        encoding, errors : the encoding and error handler used to decode the
            binary stream to strings. Must be the same as the charset defined
            for the page sending the form (content-type : meta http-equiv or
            header)

        """
    def __repr__(self) -> str:
        """Return a printable representation."""
    def __iter__(self): ...
    def __getattr__(self, name): ...
    def __getitem__(self, key):
        """Dictionary style indexing."""
    def getvalue(self, key, default=None):
        """Dictionary style get() method, including 'value' lookup."""
    def getfirst(self, key, default=None):
        """Return the first value received."""
    def getlist(self, key):
        """Return list of received values."""
    def keys(self):
        """Dictionary style keys() method."""
    def __contains__(self, key) -> bool:
        """Dictionary style __contains__ method."""
    def __len__(self) -> int:
        """Dictionary style len(x) support."""
    def __nonzero__(self): ...
    def read_urlencoded(self) -> None:
        """Internal: read data in query string format."""
    FieldStorageClass: Incomplete
    def read_multi(self, environ, keep_blank_values, strict_parsing) -> None:
        """Internal: read a part that is itself multipart."""
    def read_single(self) -> None:
        """Internal: read an atomic part."""
    bufsize: Incomplete
    file: Incomplete
    def read_binary(self) -> None:
        """Internal: read binary data."""
    def read_lines(self) -> None:
        """Internal: read lines until EOF or outerboundary."""
    __file: Incomplete
    def __write(self, line) -> None:
        """line is always bytes, not string"""
    def read_lines_to_eof(self) -> None:
        """Internal: read lines until EOF."""
    def read_lines_to_outerboundary(self) -> None:
        """Internal: read lines until outerboundary.
        Data is read as bytes: boundaries and line ends must be converted
        to bytes for comparisons.
        """
    def skip_lines(self) -> None:
        """Internal: skip lines until outer boundary if defined."""
    def make_file(self):
        """Overridable: return a readable & writable file.

        The file will be used as follows:
        - data is written to it
        - seek(0)
        - data is read from it

        The file is opened in binary mode for files, in text mode
        for other fields

        This version opens a temporary file for reading and writing,
        and immediately deletes (unlinks) it.  The trick (on Unix!) is
        that the file can still be used, but it can't be opened by
        another process, and it will automatically be deleted when it
        is closed or when the current process terminates.

        If you want a more permanent file, you derive a class which
        overrides this method.  If you want a visible temporary file
        that is nevertheless automatically deleted when the script
        terminates, try defining a __del__ method in a derived class
        which unlinks the temporary files you have created.

        """

def print_exception(type=None, value=None, tb=None, limit=None) -> None: ...
def print_environ(environ=...) -> None:
    """Dump the shell environment as HTML."""

def print_form(form) -> None:
    """Dump the contents of a form as HTML."""

def print_directory() -> None:
    """Dump the current directory as HTML."""

def print_arguments() -> None: ...
def print_environ_usage() -> None:
    """Dump a list of environment variables used by CGI as HTML."""

def escape(s, quote=None):
    """Deprecated API."""
