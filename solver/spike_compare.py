"""Require the compiled deep search to recover each witness on all 289 rows."""

import tempfile
from pathlib import Path

from solver.deep import compare
from solver.exhaustion import digest
from solver.pilot_report import grid
from solver.run import BINARY
from solver.spikes import constants, witnesses


def main():
    binary = BINARY.resolve()
    print("Rattle binary", digest(binary.read_bytes()))
    with tempfile.TemporaryDirectory() as directory:
        for value in sorted(constants()):
            found = witnesses(value)
            for point, w in found.items():
                base = w.copy()
                base[0] = -3 if w[0] != -3 else -2
                expected = grid(w)
                if [p for p, z in expected.items() if z != value] != [point]:
                    raise ValueError("incorrect witness")
                rows = [[*p, z] for p, z in expected.items()]
                if compare(binary, Path(directory) / "request", base, rows) != w:
                    raise ValueError("wrong witness edit")
            print(value, len(found), "exact witness edits matched", flush=True)


if __name__ == "__main__":
    main()
