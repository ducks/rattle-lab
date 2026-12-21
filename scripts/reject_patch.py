"""Demonstrate rejection of the actual stale bias against the fixed contract."""

import shutil
import tempfile
from pathlib import Path

from binaries import check_binaries
from lab import ROOT, characterize


def reject():
    source = ROOT / "examples/patch"
    with tempfile.TemporaryDirectory() as tmp:
        damaged = Path(tmp) / "patch"
        shutil.copytree(source, damaged)
        code = damaged / "src/main.rt"
        text = code.read_text()
        if text.count("2 * u + 1") != 1:
            raise ValueError("patch layout changed")
        code.write_text(text.replace("2 * u + 1", "2 * u + 3"))
        if code.read_bytes() != (ROOT / "examples/network/src/main.rt").read_bytes():
            raise ValueError("mutation did not restore the damaged implementation")
        check_binaries([(damaged, characterize(source))], False, reject_returns=True)
        print("Rattle left the mutated patch return obligation open.")


if __name__ == "__main__":
    reject()
