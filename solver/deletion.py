"""Compare the frozen hybrid with stopping immediately after deletion."""

import json
import multiprocessing
import time
from itertools import islice
from pathlib import Path
from unittest.mock import patch

from solver import hybrid
from solver.deep import trials
from solver.exhaustion import VERSION, checker, digest
from solver.hybrid_trials import attempt
from solver.pilot_check import verify
from solver.run import BINARY

SEED = 2026122503
N = 30
ARMS = ("hybrid", "deletion")
OUT = Path("target/deletion")


def paired(job):
    _, method, _ = job
    optimize = hybrid.optimize
    event = {"phase": "not_reached"}

    def boundary(grid, fixed, seeds):
        if method == "deletion":
            event["phase"] = "skipped"
            raise hybrid.PlanningLimit
        event["phase"] = "entered"
        start = time.monotonic()
        try:
            result = optimize(grid, fixed, seeds)
            event["phase"] = "returned"
            return result
        finally:
            event["seconds"] = round(time.monotonic() - start, 4)

    # One job per process. Never modify the oracle, guard or proof checks.
    with patch.object(hybrid, "optimize", boundary):
        result = attempt(job)
    result["cover"] = event
    return result


def main():
    OUT.mkdir(exist_ok=True)
    jobs = [
        (i, m, c)
        for i, c in enumerate(islice(trials(SEED), N))
        for m in (ARMS if i % 2 == 0 else reversed(ARMS))
    ]
    ctx = multiprocessing.get_context("spawn")
    paths = []
    with ctx.Pool(4, maxtasksperchild=1) as pool:
        for r in pool.imap_unordered(paired, jobs):
            path = OUT / f"{r['case']}-{r['method']}.json"
            path.write_text(json.dumps(r))
            paths.append(path)
            print(path.stem, r["status"], len(r["rows"]), r["cover"], flush=True)
    with checker() as (binary, source, proof):
        data = {
            "seed": SEED,
            "source": source,
            "verus": VERSION,
            "proof": proof,
            "rattle_binary": digest(BINARY.read_bytes()),
            "runs": [],
        }
        print(proof, flush=True)
        with ctx.Pool(4, maxtasksperchild=1) as pool:
            for r in pool.imap_unordered(verify, [(p, binary) for p in sorted(paths)]):
                print(
                    r["case"],
                    r["method"],
                    r["status"],
                    *[
                        r[k]["status"]
                        for k in ("rattle", "antt", "exhaustion")
                        if k in r
                    ],
                    flush=True,
                )
                data["runs"].append(r)
                (OUT / "results.json").write_text(json.dumps(data))
    data["runs"].sort(key=lambda r: (r["case"], r["method"]))
    (OUT / "results.json").write_text(json.dumps(data) + "\n")


if __name__ == "__main__":
    main()
