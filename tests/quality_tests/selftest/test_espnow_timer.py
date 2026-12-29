import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest


def test_check_wait_requires_started_timer(monkeypatch: pytest.MonkeyPatch) -> None:
    utime = ModuleType("utime")
    utime.sleep = lambda seconds: None
    utime.sleep_ms = lambda milliseconds: None
    utime.ticks_ms = lambda: 0
    utime.ticks_diff = lambda a, b: a - b
    monkeypatch.setitem(sys.modules, "utime", utime)

    path = Path(__file__).parents[1] / "feat_espnow" / "check_utils" / "timer.py"
    spec = importlib.util.spec_from_file_location("espnow_timer", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    timer = module.Timer(100)
    with pytest.raises(TypeError):
        timer.check_wait()
    timer.start()
    assert timer.check_wait()
