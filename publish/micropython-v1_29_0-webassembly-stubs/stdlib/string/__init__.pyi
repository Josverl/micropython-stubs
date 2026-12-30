# Micropython v1.29.0 frozen stubs
from _typeshed import Incomplete

whitespace: str
ascii_lowercase: str
ascii_uppercase: str
ascii_letters: str = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
digits: str
hexdigits: str = "0123456789abcdefABCDEF"
octdigits: str
punctuation: str
printable: str = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~ \t\n\r\x0b\x0c"

def translate(s, map): ...
