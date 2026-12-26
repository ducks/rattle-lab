"""Predict budget exhaustion before running architecture search."""

import json
import multiprocessing
from collections import Counter
from itertools import islice
from pathlib import Path

from solver.adaptive import GRID, decide, outputs, validate_base
from solver.deep import evaluate, trials
from solver.exhaustion import VERSION, checker, digest
from solver.hybrid_trials import attempt
from solver.pilot_check import verify
from solver.run import BINARY

SEED = 2026122504
COUNT = 60
OUT = Path("target/difficulty")


def predict(base):
    validate_base(base)
    values = Counter(outputs(base))
    distinct = len(values)
    modal = max(values.values())
    return {
        "distinct": distinct,
        "modal": modal,
        "warn": distinct <= 10 and 2 * modal > len(GRID),
    }


def opening(base, ask):
    prefix = []
    while (d := decide(base, prefix))["status"] == "query":
        x, y = d["input"]
        prefix.append([x, y, ask(x, y)])
    if "weights" not in d:
        raise ValueError("no provisional behavior")
    return {"prefix": prefix, "prediction": predict(d["weights"])}


def main():
    OUT.mkdir(exist_ok=True)
    cases = list(islice(trials(SEED), COUNT))
    before = [predict(base) for _, base, _ in cases]
    (OUT / "before.json").write_text(json.dumps(before))
    print("Warnings before any queries", sum(p["warn"] for p in before), flush=True)
    # Independent replay of the same deterministic opening. No forecast
    # is provided to the timed hybrid or to the proof workers.
    updated = []
    for target, base, _ in cases:
        updated.append(opening(base, lambda x, y, w=target: evaluate(w, x, y)))
    (OUT / "opening.json").write_text(json.dumps(updated))
    paths = []
    ctx = multiprocessing.get_context("spawn")
    with ctx.Pool(4, maxtasksperchild=1) as pool:
        for r in pool.imap_unordered(
            attempt, [(i, "hybrid", c) for i, c in enumerate(cases)]
        ):
            i = r["case"]
            path = OUT / f"{i:02}.json"
            path.write_text(json.dumps(r))
            paths.append(path)
            print(i, r["status"], len(r["rows"]), flush=True)
    with checker() as (binary, sha, proof):
        data = {
            "seed": SEED,
            "source": sha,
            "proof": proof,
            "verus": VERSION,
            "rattle_binary": digest(BINARY.read_bytes()),
            "runs": [],
        }
        print(proof, flush=True)
        with ctx.Pool(4, maxtasksperchild=1) as pool:
            for r in pool.imap_unordered(
                verify, [(path, binary) for path in sorted(paths)]
            ):
                i = r["case"]
                r.update(before=before[i], opening=updated[i])
                data["runs"].append(r)
                print(
                    i,
                    r["status"],
                    *[
                        r[k]["status"]
                        for k in ("rattle", "antt", "exhaustion")
                        if k in r
                    ],
                    flush=True,
                )
                (OUT / "results.json").write_text(json.dumps(data))
    data["runs"].sort(key=lambda r: r["case"])
    (OUT / "results.json").write_text(json.dumps(data) + "\n")


if __name__ == "__main__":
    main()
