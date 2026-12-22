"""Evaluator and independent post-run replay for candidate-driven queries."""

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from ollo.forward import forward
from repair.ambiguity import START, candidates, filter_rows
from repair.proof import HEADER, check, claim, reference
from repair.run import DIGEST, GRID, REV, benchmark, evaluate, visible
from repair.selector import search


def label_claim(i, target, point, value):
    x, y = point
    return f"""
abbrev oracle{i} : ℕ → ℕ → ℕ
oracle{i} u v = {reference(target)}
result{i} : oracle{i} {x + 8} {y + 8} ≡ {value + 462}
result{i} = refl
"""


def score(case, initial, policy, retries, terms):
    pool = initial
    agent = search(tuple(initial), tuple(GRID), policy, retries)
    stats = Counter(cases=1, accepted=0, queries=0, optimal=0, identified=0)
    reply = None
    accepted = False
    while True:
        try:
            kind, item = agent.send(reply)
        except StopIteration:
            break
        if accepted:
            raise ValueError("continued after success")
        if kind == "guess":
            if item not in pool:
                raise ValueError("inconsistent guess")
            _, witness, _ = evaluate(case, item, visible(case)[:START])
            key = ("guess", item)
            if key not in terms:
                terms[key] = claim(len(terms), case, item, witness)
            accepted = witness is None
            stats.update(
                guesses=1, accepted=int(accepted), identified=int(len(pool) == 1)
            )
            reply = accepted
            pool = [w for w in pool if w != item]
        elif kind == "query":
            if item not in GRID:
                raise ValueError("outside grid")
            reply = forward(case["target"], *item)
            key = ("query", item)
            if key not in terms:
                terms[key] = label_claim(len(terms), case["target"], item, reply)
            survivors = filter_rows(pool, [(*item, reply)])
            # Hindsight only. The selector never receives this statistic.
            optimum = min(
                sum(forward(w, *xy) == z for w in pool)
                for xy in GRID
                for z in [forward(case["target"], *xy)]
            )
            if not 0 < len(survivors) < len(pool):
                raise ValueError("uninformative query")
            stats.update(queries=1, optimal=int(len(survivors) == optimum))
            pool = survivors
        else:
            raise ValueError(kind)
    if stats["queries"] > 2 or not 1 <= stats["guesses"] <= (3 if retries else 1):
        raise ValueError("budget violation")
    return stats


def experiment(cases):
    totals = defaultdict(Counter)
    digest = hashlib.sha256()
    seconds = 0
    count = 0
    for case in cases:
        rows = visible(case)
        initial = candidates(case["base"], case["edits"], rows[:START])
        if filter_rows(initial, rows) != [tuple(case["target"])]:
            raise ValueError("invalid control")
        if len(initial) == 1:
            continue
        terms = {}
        for mode in ("retry", "single"):
            for policy in ("first", "minimax"):
                key = f"{case['split']}/{mode}/{policy}"
                totals[key].update(score(case, initial, policy, mode == "retry", terms))
        body = "".join(terms.values())
        digest.update((HEADER + body).encode())
        seconds += check(body)
        count += len(terms)
    return {
        "suite": DIGEST if len(cases) == 240 else "public smoke",
        "ollo": REV,
        "rattle": Path("repair/revision").read_text().strip(),
        "results": totals,
        "proof_sha256": digest.hexdigest(),
        "checker_seconds": round(seconds, 3),
        "decisions": count,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ollo", type=Path)
    args = parser.parse_args()
    fixture = json.loads(Path("ollo/practice.json").read_text())
    fixture["visible"].sort(key=lambda row: row[2] != row[3])
    target = fixture["target"]
    check(label_claim(0, target, (0, 0), forward(target, 0, 0) + 1), reject=True)
    result = experiment(benchmark(args.ollo) if args.ollo else [fixture])
    if not result["results"]:
        raise ValueError("no ambiguous cases")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
