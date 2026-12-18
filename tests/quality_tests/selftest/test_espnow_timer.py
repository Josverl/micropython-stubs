import runpy
import sys
from pathlib import Path
from types import ModuleType

import pytest


def test_check_wait_requires_a_started_timer(monkeypatch):
    delays = []
    utime = ModuleType("utime")
    vars(utime).update(
        sleep=lambda _: None,
        sleep_ms=delays.append,
        ticks_ms=lambda: 0,
        ticks_diff=lambda later, earlier: later - earlier,
    )
    monkeypatch.setitem(sys.modules, "utime", utime)
    snippet = Path(__file__).resolve().parents[1] / "feat_espnow" / "check_utils" / "timer.py"
    timer = runpy.run_path(str(snippet))["Timer"](100)

    with pytest.raises(TypeError, match="requires a started timer"):
        timer.check_wait(5)

    timer.start()
    assert timer.check_wait(5)
    assert delays == [5]
