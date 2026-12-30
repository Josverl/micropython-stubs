"""
Module: 'unittest.__main__' from micropython-lib

location: python-stdlib/unittest-discover/unittest/__main__.py
"""

from _typeshed import Incomplete
from micropython import const as const
from unittest import TestResult as TestResult, TestRunner as TestRunner, TestSuite as TestSuite

def _run_test_module(runner: TestRunner, module_name: str, *extra_paths: list[str]): ...

_DIR_TYPE: int

def _run_all_in_dir(runner: TestRunner, path: str, pattern: str, top: str): ...
def _discover(runner: TestRunner): ...

PATH_SEP: Incomplete

def _dirname_filename_no_ext(path): ...
def discover_main() -> None: ...
