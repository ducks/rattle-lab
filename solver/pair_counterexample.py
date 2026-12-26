"""Post-hoc case 12. Coverage by pairs can miss collective savings."""

import json
import subprocess
from itertools import combinations

from solver.pair_predict import OLD, p
from solver.pair_score import unpack


def audit(choices, rows, lines):
    c = choices[12]
    r = rows[12]
    if (
        c["code"] != 8454772
        or r["old_min"] != 4
        or len(r["savings"]) != 23
        or any(r["counts"][i - 49] for i in r["savings"])
    ):
        raise ValueError("counterexample drift")
    raw, hidden = json.loads(lines[12])
    if hidden:
        raise ValueError("hidden differences")
    ds = [unpack(v) for v in raw]
    first = r["savings"][0]
    hit = [d & OLD for d in ds if d >> first & 1]
    # Verify directly that every pair intersects but the family does not.
    common = OLD
    for i, a in enumerate(hit):
        common &= a
        if any(not a & b for b in hit[:i]):
            raise ValueError("unexpected disjoint pair")
    if common:
        raise ValueError("old point hits everything")
    seen = [sum(1 << i for i, d in enumerate(ds) if d >> j & 1) for j in range(49)]
    full = (1 << len(ds)) - 1
    triples = 0
    for a, b, h in combinations(seen, 3):
        if a | b | h == full:
            raise ValueError("three old points suffice")
        triples += 1
    print("Case 12. Old triples excluded", triples)
    print(
        "Shared outside question",
        p.GRID[first],
        "hits",
        len(hit),
        "of",
        len(ds),
        "patterns. Pairwise intersections, no common old point.",
    )
    # Find an old four and a new three without the DP, then check both
    # on every concrete parameter vector. For the old four, the extra
    # outside question must not be given to the checker.
    old = next(
        ids
        for ids in combinations(range(49), 4)
        if seen[ids[0]] | seen[ids[1]] | seen[ids[2]] | seen[ids[3]] == full
    )
    print("Old four", [p.GRID[i] for i in old])
    queries = []
    for j in r["savings"]:
        extra = sum(1 << i for i, d in enumerate(ds) if d >> j & 1)
        a, b = next(
            (a, b)
            for a, b in combinations(range(49), 2)
            if seen[a] | seen[b] | extra == full
        )
        queries.append((j, a, b))
    print("First replacement", [p.GRID[i] for i in queries[0]])
    request = "\n".join(
        " ".join(map(str, [c["code"], *ids])) for ids in [old, *queries]
    )
    out = subprocess.check_output(
        ["target/pair-layers", "audit"], input=request, text=True
    )
    if out.splitlines() != ["ok"] * 24:
        raise ValueError("direct replay failed")
    print("Direct replay passed for old four and all 23 replacements")
