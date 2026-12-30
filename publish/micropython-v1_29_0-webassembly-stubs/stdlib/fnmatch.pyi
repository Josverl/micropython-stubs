# Micropython v1.29.0 frozen stubs

from _typeshed import Incomplete
__all__ = ["fnmatch", "filter", "fnmatchcase", "translate"]

def fnmatch(name, pat):
    """Test whether FILENAME matches PATTERN.

    Patterns are Unix shell style:

    *       matches everything
    ?       matches any single character
    [seq]   matches any character in seq
    [!seq]  matches any char not in seq

    An initial period in FILENAME is not special.
    Both FILENAME and PATTERN are first case-normalized
    if the operating system requires it.
    If you don't want this, use fnmatchcase(FILENAME, PATTERN).
    """

def filter(names, pat):
    """Return the subset of the list NAMES that match PAT."""

def fnmatchcase(name, pat):
    """Test whether FILENAME matches PATTERN, including case.

    This is a version of fnmatch() which doesn't case-normalize
    its arguments.
    """

def translate(pat):
    """Translate a shell PATTERN to a regular expression.

    There is no way to quote meta-characters.
    """

# inspect: arity=1
def normcase(*args, **kwargs) -> Incomplete: ...

# inspect: arity=1
def re_escape(*args, **kwargs) -> Incomplete: ...

# inspect: arity=1
def _compile_pattern(*args, **kwargs) -> Incomplete: ...
