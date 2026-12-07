"""
Module: 'pwd' from micropython-lib

location: unix-ffi/pwd/pwd.py
"""

from typing import NamedTuple

from _typeshed import Incomplete

libc: Incomplete
getpwnam_: Incomplete

class struct_passwd(NamedTuple):
    pw_name: Incomplete
    pw_passwd: Incomplete
    pw_uid: Incomplete
    pw_gid: Incomplete
    pw_gecos: Incomplete
    pw_dir: Incomplete
    pw_shell: Incomplete

def getpwnam(user): ...
