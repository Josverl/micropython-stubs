"""
Module: 'sqlite3' from micropython-lib

location: unix-ffi/sqlite3/sqlite3.py
"""

from _typeshed import Incomplete

sq3: Incomplete
sqlite3_open: Incomplete
sqlite3_config: Incomplete
sqlite3_get_autocommit: Incomplete
sqlite3_close: Incomplete
sqlite3_prepare: Incomplete
sqlite3_finalize: Incomplete
sqlite3_step: Incomplete
sqlite3_column_count: Incomplete
sqlite3_column_type: Incomplete
sqlite3_column_int: Incomplete
sqlite3_column_double: Incomplete
sqlite3_column_text: Incomplete
sqlite3_last_insert_rowid: Incomplete
sqlite3_errmsg: Incomplete
SQLITE_OK: int
SQLITE_ERROR: int
SQLITE_BUSY: int
SQLITE_MISUSE: int
SQLITE_ROW: int
SQLITE_DONE: int
SQLITE_INTEGER: int
SQLITE_FLOAT: int
SQLITE_TEXT: int
SQLITE_BLOB: int
SQLITE_NULL: int
SQLITE_CONFIG_URI: int
LEGACY_TRANSACTION_CONTROL: int

class Error(Exception): ...

def check_error(db, s) -> None: ...
def get_ptr_size(): ...
def __prepare_stmt(db, sql): ...
def __exec_stmt(db, sql) -> None: ...
def __is_dml(sql): ...

class Connections:
    db: Incomplete
    isolation_level: Incomplete
    autocommit: Incomplete
    def __init__(self, db, isolation_level, autocommit) -> None: ...
    def commit(self) -> None: ...
    def rollback(self) -> None: ...
    def cursor(self): ...
    def close(self) -> None: ...

class Cursor:
    db: Incomplete
    isolation_level: Incomplete
    autocommit: Incomplete
    stmt: Incomplete
    def __init__(self, db, isolation_level, autocommit) -> None: ...
    def __quote(val): ...
    num_cols: Incomplete
    lastrowid: Incomplete
    def execute(self, sql, params=None) -> None: ...
    def close(self) -> None: ...
    def __make_row(self): ...
    def fetchone(self): ...

def connect(fname, uri: bool = False, isolation_level: str = "", autocommit=...): ...
