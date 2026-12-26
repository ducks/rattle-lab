"""Paired evaluation with isolated wall limits and a shared verified checker."""

import json
import multiprocessing
import sys
from itertools import islice
from pathlib import Path

from solver.adaptive import outputs
from solver.deep import evaluate, trials
from solver.exhaustion import VERSION, checker, digest
from solver.hybrid import CAP, hybrid
from solver.pilot import SEED, Budget, arm, measured
from solver.pilot_check import verify
from solver.run import BINARY

FRESH = 2026122502


def attempt(job):
    i, method, case = job
    if method == "previous":
        return arm(job)
    target, base, _ = case
    trace = []
    metrics = {}
    report = {
        "case": i,
        "method": method,
        "rows": trace,
        "target": target,
        "base": base,
        "plan": metrics,
    }

    def ask(x, y):
        if len(trace) >= CAP:
            raise Budget
        answer = evaluate(target, x, y)
        trace.append([x, y, answer])
        return answer

    def run():
        result = hybrid(base, ask, metrics)
        report["status"] = result["status"]
        if "weights" in result:
            report["patch"] = result["weights"]

    measured(report, run, 45)
    if "patch" in report:
        report["wrong_inputs"] = sum(
            a != b for a, b in zip(outputs(report["patch"]), outputs(target))
        )
    return report


def main(dev):
    seed = SEED if dev else FRESH
    folder = Path("target/hybrid-dev" if dev else "target/hybrid")
    folder.mkdir(exist_ok=True)
    cases = list(islice(trials(seed), 10 if dev else 100))
    jobs = [
        (i, m, c)
        for i, c in enumerate(cases)
        if not dev or i in (4, 5, 6)
        for m in (("hybrid",) if dev else ("hybrid", "previous"))
    ]
    context = multiprocessing.get_context("spawn")
    paths = []
    with context.Pool(3 if dev else 5, maxtasksperchild=1) as pool:
        for result in pool.imap_unordered(attempt, jobs):
            key = str(result["case"]) + "-" + result["method"]
            path = folder / (key + ".json")
            path.write_text(json.dumps(result))
            paths.append(path)
            print(
                key,
                result["status"],
                len(result["rows"]),
                result["wall"],
                result.get("plan", ""),
                flush=True,
            )
    with checker() as (binary, sha, proof):
        data = {
            "seed": seed,
            "verus": VERSION,
            "source": sha,
            "proof": proof,
            "rattle_binary": digest(BINARY.read_bytes()),
            "runs": [],
        }
        print(proof, flush=True)
        with context.Pool(4, maxtasksperchild=1) as pool:
            for item in pool.imap_unordered(
                verify, [(path, binary) for path in sorted(paths)]
            ):
                data["runs"].append(item)
                print(
                    "verified stages",
                    item["case"],
                    item["method"],
                    *[
                        item[k]["status"]
                        for k in ("rattle", "antt", "exhaustion")
                        if k in item
                    ],
                    flush=True,
                )
                (folder / "results.json").write_text(json.dumps(data))
    data["runs"].sort(key=lambda r: (r["case"], r["method"]))
    (folder / "results.json").write_text(json.dumps(data) + "\n")


if __name__ == "__main__":
    if sys.argv[1:] not in (["dev"], ["fresh"]):
        raise SystemExit("choose dev or fresh")
    main(sys.argv[1] == "dev")
