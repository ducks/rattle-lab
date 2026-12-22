"""Freeze the repair space and vary only information released after a miss."""

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from ollo.forward import forward
from repair.agent import neighbors
from repair.proof import HEADER, check, claim
from repair.run import DIGEST, GRID, LIMIT, REV, benchmark, evaluate, visible

PREFIXES = (1, 3, 6, 12)
START = 3


def fits(weights, rows):
    return all(forward(weights, x, y) == z for x, y, z in rows)


def candidates(base, budget, rows):
    return sorted(
        w for n in range(1, budget + 1) for w in neighbors(base, n) if fits(w, rows)
    )


def filter_rows(pool, rows):
    return [w for w in pool if fits(w, rows)]


def prune_witness(pool, target):
    # Oracle-assisted follow-up. Minimize surviving consistent repairs.
    def choices():
        for x, y in GRID:
            goal = forward(target, x, y)
            got = forward(pool[0], x, y)
            if got != goal:
                yield sum(forward(w, x, y) == goal for w in pool), (x, y, got, goal)

    return min(choices())[1]


def trial(case, pool, arm, certify):
    observations = visible(case)
    rows = observations[:START]
    history = []
    for attempt in range(LIMIT):
        patch = pool[0]
        stats, witness, _ = evaluate(case, patch, rows)
        if arm == "prune" and witness is not None:
            witness = prune_witness(pool, case["target"])
        history.append((patch, witness, stats["errors"], stats["regressed"], len(pool)))
        if certify:
            yield (patch, witness)
        if witness is None:
            break
        if arm == "next":
            rows.append(observations[START + attempt])
        elif arm in ("plain", "checked", "prune"):
            x, y, _, z = witness
            rows.append((x, y, z))
        elif arm != "reject":
            raise ValueError(arm)
        pool = filter_rows(pool[1:], rows)
    return history


def simulate(case, pool, arm):
    # Unchecked trajectories use the Python evaluator alone.
    stream = trial(case, pool, arm, False)
    try:
        next(stream)
    except StopIteration as done:
        return done.value
    raise RuntimeError("unexpected proof request")


def experiment(cases):
    counts = defaultdict(Counter)
    outcomes = defaultdict(Counter)
    streams = {}
    expected = {}
    for case in cases:
        split = case["split"]
        rows = visible(case)
        pool = candidates(case["base"], case["edits"], rows[:1])
        for n in PREFIXES:
            pool = filter_rows(pool, rows[:n])
            counts[split].update({f"ambiguous_{n}": int(len(pool) > 1)})
            if n == START:
                initial = pool
        if pool != [tuple(case["target"])]:
            raise ValueError("twelve-row control failed")
        counts[split].update(cases=1)
        if len(initial) == 1:
            continue
        key = case["id"]
        expected[key] = {
            arm: simulate(case, initial, arm)
            for arm in ("reject", "next", "plain", "prune")
        }
        streams[key] = (case, trial(case, initial, "checked", True))

    misses = defaultdict(list)
    digest = hashlib.sha256()
    batches = []
    for attempt in range(LIMIT + 1):
        terms = []
        for key, (case, stream) in list(streams.items()):
            try:
                request = next(stream)
            except StopIteration as done:
                if done.value != expected[key]["plain"]:
                    raise ValueError("equal-information trajectories diverged")
                expected[key]["checked"] = done.value
                del streams[key]
                continue
            if request != expected[key]["plain"][attempt][:2]:
                raise ValueError("proposal or witness mismatch")
        # Audit every policy even when checked search ended sooner.
        for case in cases:
            key = case["id"]
            if key not in expected:
                continue
            unique = {
                history[attempt][:2]
                for history in expected[key].values()
                if len(history) > attempt
            }
            for patch, witness in sorted(unique):
                terms.append(claim(len(terms), case, patch, witness))
        if terms:
            for i in range(0, len(terms), 24):
                body = "".join(terms[i : i + 24])
                digest.update((HEADER + body).encode())
                batches.append(check(body))
    if streams:
        raise RuntimeError("incomplete proof replay")
    for case in cases:
        key = case["id"]
        if key not in expected:
            continue
        split = case["split"]
        if expected[key]["plain"][-1][1] is not None:
            misses[split].append(
                {
                    arm: [item[4] for item in expected[key][arm]]
                    for arm in ("plain", "prune")
                }
            )
        for arm, history in expected[key].items():
            outcomes[f"{split}/{arm}"].update(
                cases=1,
                first=int(history[0][1] is None),
                accepted=int(history[-1][1] is None),
                attempts=len(history),
                errors=history[-1][2],
                regressions=history[-1][3],
            )
    return {
        "ollo": REV,
        "suite": DIGEST if len(cases) == 240 else "practice fixture",
        "rattle": Path("repair/revision").read_text().strip(),
        "prefixes": counts,
        "first_mismatch_failures_pool_sizes": misses,
        "ambiguous_only": outcomes,
        "proof_sha256": digest.hexdigest(),
        "checker_seconds": round(sum(batches), 3),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ollo", type=Path)
    args = parser.parse_args()
    fixture = json.loads(Path("ollo/practice.json").read_text())
    pool = candidates(fixture["base"], fixture["edits"], visible(fixture)[:1])
    wrong = next(w for w in pool if list(w) != fixture["target"])
    check(claim(0, fixture, wrong, None), reject=True)
    if not args.ollo:
        # Public diagnostic only. Keep three unchanged outputs first.
        fixture["visible"].sort(key=lambda row: row[2] != row[3])
    report = experiment(benchmark(args.ollo) if args.ollo else [fixture])
    if not args.ollo and report["ambiguous_only"]["practice/checked"]["accepted"] != 1:
        raise RuntimeError("public repair failed")
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
