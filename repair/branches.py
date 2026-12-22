"""Exhaustively test the two-query tree under alternative candidate labels."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from ollo.forward import forward
from repair.ambiguity import START, candidates
from repair.run import DIGEST, GRID, benchmark, visible
from repair.selector import select


def leaves(pool, depth=2):
    point = select(pool, GRID, "minimax") if depth and len(pool) > 1 else None
    if point is None:
        yield pool
        return
    groups = defaultdict(list)
    for w in pool:
        groups[forward(w, *point)].append(w)
    for group in groups.values():
        yield from leaves(group, depth - 1)


def audit(cases):
    results = defaultdict(Counter)
    for case in cases:
        pool = candidates(case["base"], case["edits"], visible(case)[:START])
        if len(pool) < 2:
            continue
        partitions = list(leaves(pool))
        if sorted(w for group in partitions for w in group) != pool:
            raise ValueError("partition lost candidates")

        def behavior(w):
            return tuple(forward(w, *xy) for xy in GRID)

        ambiguous = [g for g in partitions if len(g) > 1]
        distinct = [g for g in ambiguous if len({behavior(w) for w in g}) > 1]
        third = [
            sub
            for group in distinct
            for sub in leaves(group, 1)
            if len({behavior(w) for w in sub}) > 1
        ]
        results[case["split"]].update(
            pools=1,
            third_unresolved_behavior_weights=sum(map(len, third)),
            candidates=len(pool),
            unresolved_pools=int(bool(ambiguous)),
            unresolved_weights=sum(map(len, ambiguous)),
            unresolved_behavior_pools=int(bool(distinct)),
            unresolved_behavior_weights=sum(map(len, distinct)),
        )
    return {"suite": DIGEST, "python_only": results}


if __name__ == "__main__":
    print(json.dumps(audit(benchmark(Path(sys.argv[1]))), indent=2, sort_keys=True))
