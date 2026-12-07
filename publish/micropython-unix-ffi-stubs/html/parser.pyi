"""
Module: 'html.parser' from micropython-lib

location: unix-ffi/html.parser/html/parser.py
"""

import _markupbase

from _typeshed import Incomplete

interesting_normal: Incomplete
incomplete: Incomplete
entityref: Incomplete
charref: Incomplete
starttagopen: Incomplete
piclose: Incomplete
commentclose: Incomplete
tagfind: Incomplete
tagfind_tolerant: Incomplete
attrfind: Incomplete
attrfind_tolerant: Incomplete
locatestarttagend: Incomplete
locatestarttagend_tolerant: Incomplete
endendtag: Incomplete
endtagfind: Incomplete

class HTMLParseError(Exception):
    """Exception raised for all parse errors."""

    msg: Incomplete
    lineno: Incomplete
    offset: Incomplete
    def __init__(self, msg, position=(None, None)) -> None: ...
    def __str__(self) -> str: ...

class HTMLParser(_markupbase.ParserBase):
    """Find tags and other markup and call handler functions.

    Usage:
        p = HTMLParser()
        p.feed(data)
        ...
        p.close()

    Start tags are handled by calling self.handle_starttag() or
    self.handle_startendtag(); end tags by self.handle_endtag().  The
    data between tags is passed from the parser to the derived class
    by calling self.handle_data() with the data as argument (the data
    may be split up in arbitrary chunks).  Entity references are
    passed by calling self.handle_entityref() with the entity
    reference as the argument.  Numeric character references are
    passed to self.handle_charref() with the string containing the
    reference as the argument.
    """

    CDATA_CONTENT_ELEMENTS: Incomplete
    strict: Incomplete
    def __init__(self, strict: bool = False) -> None:
        """Initialize and reset this instance.

        If strict is set to False (the default) the parser will parse invalid
        markup, otherwise it will raise an error.  Note that the strict mode
        is deprecated.
        """
    rawdata: str
    lasttag: str
    interesting: Incomplete
    cdata_elem: Incomplete
    def reset(self) -> None:
        """Reset this instance.  Loses all unprocessed data."""
    def feed(self, data) -> None:
        """Feed data to the parser.

        Call this as often as you want, with as little or as much text
        as you want (may include '\\n').
        """
    def close(self) -> None:
        """Handle any buffered data."""
    def error(self, message) -> None: ...
    __starttag_text: Incomplete
    def get_starttag_text(self):
        """Return full source of start tag: '<...>'."""
    def set_cdata_mode(self, elem) -> None: ...
    def clear_cdata_mode(self) -> None: ...
    def goahead(self, end) -> None: ...
    def parse_html_declaration(self, i): ...
    def parse_bogus_comment(self, i, report: int = 1): ...
    def parse_pi(self, i): ...
    def parse_starttag(self, i): ...
    def check_for_whole_start_tag(self, i): ...
    def parse_endtag(self, i): ...
    def handle_startendtag(self, tag, attrs) -> None: ...
    def handle_starttag(self, tag, attrs) -> None: ...
    def handle_endtag(self, tag) -> None: ...
    def handle_charref(self, name) -> None: ...
    def handle_entityref(self, name) -> None: ...
    def handle_data(self, data) -> None: ...
    def handle_comment(self, data) -> None: ...
    def handle_decl(self, decl) -> None: ...
    def handle_pi(self, data) -> None: ...
    def unknown_decl(self, data) -> None: ...
    def unescape(self, s): ...
