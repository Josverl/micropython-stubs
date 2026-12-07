"""
Module: 'email._parseaddr' from micropython-lib

location: unix-ffi/email.internal/email/_parseaddr.py
"""

from _typeshed import Incomplete

__all__ = ["parsedate_tz", "parsedate", "mktime_tz", "quote"]

def parsedate_tz(data):
    """Convert a date string to a time tuple.

    Accounts for military timezones.
    """

def parsedate(data):
    """Convert a time string to a time tuple."""

def mktime_tz(data):
    """Turn a 10-tuple as returned by parsedate_tz() into a POSIX timestamp."""

def quote(str):
    """Prepare string to be used in a quoted string.

    Turns backslash and double quote characters into quoted pairs.  These
    are the only characters that need to be quoted inside a quoted string.
    Does not add the surrounding double quotes.
    """

class AddrlistClass:
    """Address parser class by Ben Escoto.

    To understand what this class does, it helps to have a copy of RFC 2822 in
    front of you.

    Note: this class interface is deprecated and may be removed in the future.
    Use email.utils.AddressList instead.
    """

    specials: str
    pos: int
    LWS: str
    CR: str
    FWS: Incomplete
    atomends: Incomplete
    phraseends: Incomplete
    field: Incomplete
    commentlist: Incomplete
    def __init__(self, field) -> None:
        """Initialize a new instance.

        `field' is an unparsed address header field, containing
        one or more addresses.
        """
    def gotonext(self):
        """Skip white space and extract comments."""
    def getaddrlist(self):
        """Parse all addresses.

        Returns a list containing all of the addresses.
        """
    def getaddress(self):
        """Parse the next address."""
    def getrouteaddr(self):
        """Parse a route address (Return-path value).

        This method just skips all the route stuff and returns the addrspec.
        """
    def getaddrspec(self):
        """Parse an RFC 2822 addr-spec."""
    def getdomain(self):
        """Get the complete domain name from an address."""
    def getdelimited(self, beginchar, endchars, allowcomments: bool = True):
        """Parse a header fragment delimited by special characters.

        `beginchar' is the start character for the fragment.
        If self is not looking at an instance of `beginchar' then
        getdelimited returns the empty string.

        `endchars' is a sequence of allowable end-delimiting characters.
        Parsing stops when one of these is encountered.

        If `allowcomments' is non-zero, embedded RFC 2822 comments are allowed
        within the parsed fragment.
        """
    def getquote(self):
        """Get a quote-delimited fragment from self's field."""
    def getcomment(self):
        """Get a parenthesis-delimited fragment from self's field."""
    def getdomainliteral(self):
        """Parse an RFC 2822 domain-literal."""
    def getatom(self, atomends=None):
        """Parse an RFC 2822 atom.

        Optional atomends specifies a different set of end token delimiters
        (the default is to use self.atomends).  This is used e.g. in
        getphraselist() since phrase endings must not include the `.' (which
        is legal in phrases)."""
    def getphraselist(self):
        """Parse a sequence of RFC 2822 phrases.

        A phrase is a sequence of words, which are in turn either RFC 2822
        atoms or quoted-strings.  Phrases are canonicalized by squeezing all
        runs of continuous whitespace into one space.
        """

class AddressList(AddrlistClass):
    """An AddressList encapsulates a list of parsed RFC 2822 addresses."""

    addresslist: Incomplete
    def __init__(self, field) -> None: ...
    def __len__(self) -> int: ...
    def __add__(self, other): ...
    def __iadd__(self, other): ...
    def __sub__(self, other): ...
    def __isub__(self, other): ...
    def __getitem__(self, index): ...
