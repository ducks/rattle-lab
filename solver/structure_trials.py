"""Fixed label budgets on fresh networks. Keep the 17-label starting sample paired."""

import hashlib
import json
import subprocess
import sys
import tempfile
from itertools import islice
from pathlib import Path

from solver.adaptive import INDEX, decide, outputs
from solver.deep import compare, evaluate, trials
from solver.run import BINARY


def trial(target, base, points, random_order):
    rows = [[x, y, evaluate(target, x, y)] for x, y in points[:17]]
    trace = []
    while True:
        try:
            result = decide(base, rows, "architecture")
        except subprocess.TimeoutExpired:
            return {"status": "timeout", "labels": len(rows), "trace": trace}
        if result["status"] == "inconsistent":
            raise ValueError("missed planted repair")
        if result["status"] != "query":
            patch = result["weights"]
            if outputs(patch) != outputs(target):
                raise ValueError("wrong resolution")
            if patch != base:
                with tempfile.TemporaryDirectory() as tmp:
                    if (
                        compare(BINARY.resolve(), Path(tmp) / "request", base, rows)
                        != patch
                    ):
                        raise ValueError("Rattle disagrees")
            return {"status": result["status"], "labels": len(rows), "trace": trace}
        if len(rows) == 32:
            return {"status": "pending", "labels": 32, "trace": trace}
        x, y = points[len(rows)] if random_order else result["input"]
        if any(row[:2] == [x, y] for row in rows):
            raise ValueError("repeated label")
        rows.append([x, y, evaluate(target, x, y)])
        trace.append(INDEX[x, y])


def corner():
    from solver.refusal import CORNER

    base = CORNER.copy()
    base[6] = 0
    rows = [[-8, -8, 0], [-8, 8, 0]]
    while True:
        result = decide(base, rows, "architecture")
        if result["status"] == "inconsistent":
            return {"status": "inconsistent", "rows": rows}
        if result["status"] != "query":
            raise ValueError("accepted wrong corner")
        if len(rows) == 32:
            return {"status": "pending", "rows": rows}
        x, y = result["input"]
        rows.append([x, y, max(0, x + y - 15)])


def run():
    report = []
    for j, (target, base, points) in enumerate(islice(trials(418), 15)):
        adaptive = trial(target, base, points, False)
        random = trial(target, base, points, True)
        report.append({"damage": j, "adaptive": adaptive, "random": random})
        print(
            j,
            *(f"{p['status']} {p['labels']}" for p in (adaptive, random)),
            file=sys.stderr,
            flush=True,
        )
    return {
        "seed": 418,
        "trials": report,
        "corner": corner(),
        "rattle_sha256": hashlib.sha256(BINARY.read_bytes()).hexdigest(),
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
