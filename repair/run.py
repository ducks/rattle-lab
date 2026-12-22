"""Offline paired experiment. The evaluator alone loads the benchmark."""

import argparse
import hashlib
import itertools
import json
import subprocess
import sys
import tempfile
import time
from collections import Counter, defaultdict
from pathlib import Path

from ollo.forward import forward
from repair.agent import exact, propose
from repair.proof import HEADER, check, claim

REV = "433223b371b13bfec29abcb5da53c54f78f92d82"
DIGEST = "9d183398ffb0287348caa7cf8d728993aa03fa7ea3c916be406fb7a09349f784"
GRID = list(itertools.product(range(-8, 9), repeat=2))
ARMS = ("visible", "witness")
LIMIT = 3


def benchmark(repo):
    with tempfile.TemporaryDirectory() as tmp:
        # Use only committed files, in a private directory outside the lab.
        archive = subprocess.check_output(["git", "-C", repo, "archive", REV, "tests"])
        subprocess.run(["tar", "-x"], input=archive, cwd=tmp, check=True)
        subprocess.run(
            [
                sys.executable,
                "-B",
                "tests/repair_lab.py",
                "generate",
                "data",
                "--seed",
                "410",
            ],
            cwd=tmp,
            check=True,
            stdout=subprocess.DEVNULL,
        )
        raw = (Path(tmp) / "data/cases.json").read_bytes()
        if hashlib.sha256(raw).hexdigest() != DIGEST:
            raise ValueError("unexpected Ollo suite")
        return json.loads(raw)


def visible(case):
    return [(x, y, z) for x, y, _, z in case["visible"]]


def evaluate(case, patch, rows):
    failed = []
    preserved = regressed = fixed = 0
    for x, y in GRID:
        before = forward(case["base"], x, y)
        goal = forward(case["target"], x, y)
        got = forward(patch, x, y)
        if got != goal:
            failed.append((x, y, got, goal))
        preserved += before == goal == got
        regressed += before == goal != got
        fixed += before != goal == got
    known = {(x, y) for x, y, _ in rows}
    fresh = next((w for w in failed if w[:2] not in known), None)
    witness = fresh or (failed[0] if failed else None)
    stats = {
        "preserved": preserved,
        "regressed": regressed,
        "fixed": fixed,
        "errors": len(failed),
        "visible_errors": sum(forward(patch, x, y) != z for x, y, z in visible(case)),
    }
    return stats, witness, fresh


def experiment(cases):
    start = time.monotonic()
    trials = {}
    for c in cases:
        base = tuple(c["base"])
        if exact(base, c["edits"], visible(c)) != tuple(c["target"]):
            raise ValueError("control mismatch")
        for arm in ARMS:
            trials[c["id"], arm] = (c, visible(c), [])
    trace = []
    seconds = []
    transcript = hashlib.sha256()
    for attempt in range(1, LIMIT + 1):
        pending = []
        proofs = {}
        for key, (c, rows, history) in trials.items():
            patch = propose(tuple(c["base"]), c["edits"], rows, history)
            stats, witness, fresh = evaluate(c, patch, rows)
            identity = (c["id"], patch, witness)
            if identity not in proofs:
                proofs[identity] = claim(len(proofs), c, patch, witness)
            pending.append((key, patch, stats, fresh))
        if not pending:
            break
        # Share identical claims within one round. No feedback before core replay.
        terms = list(proofs.values())
        transcript.update((HEADER + "".join(terms)).encode())
        elapsed = sum(
            check("".join(terms[i : i + 24])) for i in range(0, len(terms), 24)
        )
        seconds.append(
            {"round": attempt, "claims": len(terms), "seconds": round(elapsed, 3)}
        )
        for key, patch, stats, fresh in pending:
            c, rows, history = trials[key]
            history.append(patch)
            trace.append(
                dict(
                    id=key[0],
                    arm=key[1],
                    attempt=attempt,
                    split=c["split"],
                    group=key[0][:5],
                    model="counterexample" if stats["errors"] else "agreement",
                    **stats,
                )
            )
            if not stats["errors"]:
                del trials[key]
            elif key[1] == "witness" and fresh is not None:
                x, y, _, goal = fresh
                rows.append((x, y, goal))
    return {
        "proof_sha256": transcript.hexdigest(),
        "rattle": (Path("repair/revision").read_text().strip()),
        "ollo": REV,
        "suite": DIGEST if len(cases) == 240 else "practice fixture",
        "exhaustive_control": len(cases),
        "tokens": None,
        "provider_cost_usd": 0,
        "elapsed_seconds": round(time.monotonic() - start, 3),
        "checks": seconds,
        "results": summarize(trace),
        "attempts": trace,
    }


def summarize(trace):
    totals = defaultdict(Counter)
    last = {}
    for t in trace:
        k = (t["split"], t["group"], t["arm"])
        totals[k].update(
            attempts=1,
            first=int(t["attempt"] == 1 and not t["errors"]),
            visible_pass_model_fail=int(not t["visible_errors"] and t["errors"] > 0),
        )
        last[k, t["id"]] = t
    for (k, _), t in last.items():
        totals[k].update(
            cases=1,
            accepted=int(not t["errors"]),
            preserved=t["preserved"],
            regressed=t["regressed"],
            fixed=t["fixed"],
        )
    return {"/".join(k): dict(v) for k, v in sorted(totals.items())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ollo", type=Path)
    args = parser.parse_args()
    fixture = json.loads(Path("ollo/practice.json").read_text())
    wrong = fixture["base"].copy()
    wrong[-1] -= 1
    check(claim(0, fixture, wrong, None), reject=True)
    cases = benchmark(args.ollo) if args.ollo else [fixture]
    result = experiment(cases)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
