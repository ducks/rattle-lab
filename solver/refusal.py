"""Paired challenges under two planted edits. Only one edit may be returned."""

import hashlib
import json
import random
import tempfile
from collections import Counter
from itertools import combinations
from pathlib import Path

from solver.adaptive import GRID, behaviors, distinguish, observe, outputs
from solver.certificate import certify_refusals
from solver.challenge import challenges
from solver.deep import compare, evaluate
from solver.run import BINARY

CAPS = (5, 17, 64, 289)
SEEDS = (414, 415, 416)
CORNER = [0, 1, -3, 0, 0, 3, 1, -3, -3, 0, 0, 0, 0, 0, 0]


def trials(seed):
    rng = random.Random(seed)
    for i, j in combinations(range(15), 2):
        target = [rng.randint(-3, 3) for _ in range(15)]
        base = target.copy()
        for k in (i, j):
            base[k] = rng.choice([v for v in range(-3, 4) if v != target[k]])
        yield target, base, rng.sample(range(len(GRID)), len(GRID))


def initial(groups, oracle):
    pool = list(groups)
    rows = []
    while len(pool) > 1:
        i = distinguish(pool)
        x, y = GRID[i]
        label = oracle(x, y)
        rows.append([x, y, label])
        pool = observe(pool, i, label)
    return rows, pool[0] if pool else None


def audit(rows, expected, questions, oracle):
    transcript = rows.copy()
    for i in questions:
        x, y = GRID[i]
        label = oracle(x, y)
        transcript.append([x, y, label])
        if label != expected[i]:
            return transcript, "refuse"
    return transcript, "accept"


def policies(groups, base, order, oracle):
    rows, expected = initial(groups, oracle)
    if expected is None:
        return {name: (rows, "refuse") for name in ("early", "random", "two")}
    seen = {(x, y) for x, y, _ in rows}
    return {
        "early": (rows, "accept"),
        "random": audit(
            rows, expected, (i for i in order if GRID[i] not in seen), oracle
        ),
        "two": audit(rows, expected, challenges(base, rows, expected, "two"), oracle),
    }


def experiment(binary, path):
    stats = {
        kind: {
            name: {n: Counter() for n in CAPS} for name in ("early", "random", "two")
        }
        for kind in ("outside", "inside")
    }
    sizes = Counter()
    costs = Counter()
    digest = hashlib.sha256()
    mistakes = Counter()
    rejected = []
    accepted = Counter()
    longest = Counter()
    for seed in SEEDS:
        for target, base, order in trials(seed):
            groups = behaviors(base)

            def oracle(x, y, w=target):
                return evaluate(w, x, y)

            results = policies(groups, base, order, oracle)
            # Only the scoring harness gets the target's entire grid.
            truth = outputs(target)
            outside = truth not in groups
            kind = "outside" if outside else "inside"
            sizes[kind] += 1
            for name, (rows, action) in results.items():
                if len({(x, y) for x, y, _ in rows}) != len(rows):
                    raise ValueError("repeated question")
                if action == "refuse" and not outside:
                    raise ValueError("spurious refusal")
                if action == "accept" and outside:
                    if name != "early":
                        raise ValueError("missed outside behavior")
                    mistakes[
                        "keep"
                        if all(evaluate(base, x, y) == z for x, y, z in rows)
                        else "repair"
                    ] += 1
                costs[kind + "_" + name] += len(rows)
                for n in CAPS:
                    if len(rows) <= n:
                        outcome = "wrong" if action == "accept" and outside else action
                    else:
                        outcome = "pending"
                    stats[kind][name][n][outcome] += 1
            rows, action = results["two"]
            longest[kind] = max(longest[kind], len(rows))
            if action == "refuse":
                rejected.append((base, rows))
                if compare(binary, path, base, rows) is not None or all(
                    evaluate(base, x, y) == z for x, y, z in rows
                ):
                    raise ValueError("unsupported refusal")
            else:
                chosen = (
                    base
                    if all(evaluate(base, x, y) == z for x, y, z in rows)
                    else compare(binary, path, base, rows)
                )
                if chosen is None or outputs(chosen) != truth:
                    raise ValueError("bad guarded decision")
                accepted["keep" if chosen == base else "repair"] += 1
            digest.update(json.dumps([base, target, results]).encode())
    return {
        "checked_refusals": len(rejected),
        "proof_sha256": certify_refusals(rejected),
        "accepted": accepted,
        "max_guarded_labels": longest,
        "seeds": SEEDS,
        "networks": sizes,
        "early_errors": mistakes,
        "total_labels": costs,
        "by_cap": stats,
        "binary_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
        "transcripts_sha256": digest.hexdigest(),
        "rattle": Path("repair/revision").read_text().strip(),
    }


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(experiment(BINARY.resolve(), Path(tmp) / "request"), indent=2))
