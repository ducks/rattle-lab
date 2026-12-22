"""Exact bounded search and finite upper and lower certificates."""

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from ollo.forward import forward
from repair.proof import check
from repair.run import DIGEST, GRID, REV
from repair.sufficiency import pools, project, public_pool


def partition(rows, column):
    groups = defaultdict(list)
    for row in rows:
        groups[row[column]].append(row)
    return groups


def separates(rows):
    return next(
        (i for i in range(len(GRID)) if len({r[i] for r in rows}) == len(rows)), None
    )


def plan(pool):
    """Find a separating input or count all feasible two-step roots."""
    if not pool:
        raise ValueError("empty pool")
    table = {w: tuple(forward(w, *xy) for xy in GRID) for w in pool}
    rows = list(dict.fromkeys(table.values()))
    if len(rows) == 1:
        return 0, 0, {}, table
    single = separates(rows)
    if single is not None:
        return 1, None, {frozenset(rows): GRID[single]}, table
    roots = 0
    chosen = {}
    for i, point in enumerate(GRID):
        branches = partition(rows, i)
        strategy = {frozenset(rows): point}
        for group in sorted(branches.values(), key=len, reverse=True):
            if len(group) == 1:
                continue
            second = separates(group)
            if second is None:
                break
            strategy[frozenset(group)] = GRID[second]
        else:
            roots += 1
            if not chosen:
                chosen = strategy
    if not chosen:
        raise ValueError("no depth-two tree")
    return 2, roots, chosen, table


def lower_bound(pool, table, depth):
    # Cover each possible first question by a pair with equal answers
    # but a checked disagreement elsewhere on the grid.
    if not depth:
        return "", 0
    distinct = {table[w]: i for i, w in enumerate(pool)}
    rows = list(distinct)
    pairs = []
    if depth == 1:
        pairs.append((rows[0], rows[1]))
    else:
        for i in range(len(GRID)):
            if any(a[i] == b[i] for a, b in pairs):
                continue
            groups = partition(rows, i)
            pair = next(group[:2] for group in groups.values() if len(group) > 1)
            pairs.append(tuple(pair))
    text = []
    cover = "false"
    for j, (a, b) in enumerate(pairs):
        x, y = next(xy for i, xy in enumerate(GRID) if a[i] != b[i])
        left, right = f"source{distinct[a]}", f"source{distinct[b]}"
        text.append(f"""
different{j} : eqb ({left} {x + 8} {y + 8}) ({right} {x + 8} {y + 8}) ≡ false
different{j} = refl
""")
        cover = f"cond (eqb ({left} u v) ({right} u v)) true ({cover})"
    if depth == 2:
        text.append(f"""
blocked : all_below 17 (λ u. all_below 17 (λ v. {cover})) ≡ true
blocked = refl
""")
    return "".join(text), len(pairs)


def certificate(pool):
    depth, roots, strategy, table = plan(pool)

    def choose(group):
        return strategy.get(frozenset(table[w] for w in group))

    body = project(pool, depth, choose=choose, levels=depth)
    lower, pairs = lower_bound(pool, table, depth)
    return body + lower, depth, roots, pairs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ollo", type=Path)
    args = parser.parse_args()
    smoke = public_pool()
    check(project(smoke, 1, negative=True, levels=1), header="", reject=True)
    inputs = pools(args.ollo) if args.ollo else [("public", smoke)]
    digest = hashlib.sha256()
    results = defaultdict(Counter)
    seconds = 0
    hard_roots = []
    for split, pool in inputs:
        body, depth, roots, pairs = certificate(pool)
        seconds += check(body, header="")
        digest.update(body.encode())
        results[split].update(
            {
                "pools": 1,
                "assignments": len(pool),
                f"depth_{depth}": 1,
                "distinct_pairs": pairs,
            }
        )
        if len(pool) == 413:
            hard_roots.append(roots)
    if args.ollo and (
        sum(c["pools"] for c in results.values()) != 97
        or sum(c["assignments"] for c in results.values()) != 2844
    ):
        raise ValueError("coverage drift")
    print(
        json.dumps(
            {
                "suite": DIGEST if args.ollo else "public fixture",
                "ollo": REV,
                "rattle": Path("repair/revision").read_text().strip(),
                "results": results,
                "feasible_roots_413": hard_roots,
                "proof_sha256": digest.hexdigest(),
                "checker_seconds": round(seconds, 3),
            },
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
