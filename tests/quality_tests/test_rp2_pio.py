import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REFERENCE = Path(__file__).resolve().parents[2] / "reference" / "micropython" / "rp2"


@pytest.mark.parametrize("checker", ["pyright", "mypy"])
def test_pio_assembler_dsl(tmp_path: Path, checker: str) -> None:
    package = tmp_path / "rp2"
    package.mkdir()
    (package / "__init__.pyi").touch()
    for stub in REFERENCE.glob("asm_pio*.pyi"):
        shutil.copyfile(stub, package / stub.name)

    (tmp_path / "consumer.py").write_text(
        """\
# pyright: reportUnnecessaryTypeIgnoreComment=error, reportMissingModuleSource=none
from typing_extensions import assert_type
from rp2.asm_pio import clear, gpio, irq, pin, rel, wait
from rp2.asm_pio_rp2040 import _PIOInstr
from rp2.asm_pio_rp2350 import irq as irq_pico2, wait as wait_pico2
from rp2.asm_pio_rp2350 import prev  # type: ignore
from rp2.asm_pio_rp2350 import next  # type: ignore
from rp2.asm_pio_rp2350 import jmppin  # type: ignore
from rp2.asm_pio_rp2350 import irq_prev  # type: ignore
from rp2.asm_pio_rp2350 import irq_next  # type: ignore

assert_type(wait(1, gpio, 5), _PIOInstr)
assert_type(wait(1, pin, 5), _PIOInstr)
assert_type(wait(0, irq, 3)[1], _PIOInstr)
assert_type(wait_pico2(0, irq_pico2, 3), _PIOInstr)
assert_type(irq(rel(0)), _PIOInstr)
assert_type(irq(clear, 3), _PIOInstr)
wait(0, "irq", 3)  # type: ignore
irq("clear", 3)  # type: ignore
""",
        encoding="utf-8",
    )
    flags = ["--warn-unused-ignores"] if checker == "mypy" else []
    result = subprocess.run(
        [sys.executable, "-m", checker, *flags, "consumer.py"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
