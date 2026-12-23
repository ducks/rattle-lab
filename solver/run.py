"""Run a built Rattle solver on a trusted local JSON observation set."""

import argparse
import json
import tempfile
from pathlib import Path

from ollo.forward import forward
from solver.compare import label_limit, raw_search

BINARY = Path("target/solver-build/bazel-bin/solver/solver")


def solve_request(request, binary=BINARY):
    base = request["base"]
    rows = request["rows"]
    budget = request["edits"]
    cap = label_limit(len(base))
    if (
        any(type(w) is not int or abs(w) > 3 for w in base)
        or type(budget) is not int
        or budget not in (1, 2)
    ):
        raise ValueError(
            "expected one to 250 units, integer weights in [-3,3] and one or two edits"
        )
    if not 1 <= len(rows) <= 289 or any(
        len(row) != 3
        or any(type(v) is not int for v in row)
        or abs(row[0]) > 8
        or abs(row[1]) > 8
        or abs(row[2]) > cap
        for row in rows
    ):
        raise ValueError(
            "expected 1..289 integer rows [x,y,label] in the bounded domain"
        )
    with tempfile.TemporaryDirectory() as tmp:
        patch = raw_search(binary, Path(tmp) / "input", base, budget, rows)
    if patch is None:
        return {"status": "no_solution", "observations": len(rows)}
    changed = [i for i, (a, b) in enumerate(zip(base, patch, strict=True)) if a != b]
    if not 1 <= len(changed) <= budget or any(
        forward(patch, x, y) != z for x, y, z in rows
    ):
        raise ValueError("binary result failed independent validation")
    return {
        "status": "fits_observations",
        "observations": len(rows),
        "patch": patch,
        "changed": changed,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    print(json.dumps(solve_request(json.loads(args.file.read_text()))))
