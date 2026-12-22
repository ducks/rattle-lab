"""Compile candidate-only minimax partitions into bounded AnTT trees."""

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from ollo.forward import forward
from repair.ambiguity import START, candidates, filter_rows
from repair.proof import check, expression, reference
from repair.run import DIGEST, GRID, REV, benchmark, visible
from repair.selector import select

PRELUDE = Path(__file__).with_name("Tree.antt").read_text()


def dispatch(edges):
    """Balanced comparisons on a single answer. Unreachable labels are immaterial."""
    if len(edges) == 1:
        return edges[0][1]
    mid = len(edges) // 2
    return f"cond (ltb z {edges[mid][0]}) ({dispatch(edges[:mid])}) ({dispatch(edges[mid:])})"


def minimax(group):
    return select(group, GRID, "minimax")


def compile_tree(pool, budget, *, choose=minimax, levels=3):
    if not 0 <= budget <= levels <= 3 or not pool or len(set(pool)) != len(pool):
        raise ValueError("invalid pool or query budget")
    names = {w: i for i, w in enumerate(pool)}
    code = []
    representatives = {}

    def node(group, depth):
        point = choose(group) if depth < budget and len(group) > 1 else None
        if point is None:
            rep = group[0]
            for w in group:
                representatives[w] = rep
            name = f"leaf{names[rep]}"
            code.append(f"abbrev {name} : Net\n{name} u v = {expression(rep)}\n")
            # Pad early exits with ignored in-domain replies.
            for _ in range(levels - depth):
                name = f"record {{ row = 0; col = 0; next = λ _. {name} }}"
            return name
        groups = defaultdict(list)
        for w in group:
            groups[forward(w, *point) + 462].append(w)
        edges = [
            (label, node(part, depth + 1)) for label, part in sorted(groups.items())
        ]
        x, y = point
        name = f"branch{len(code)}"
        ty = "Step (" * (levels - depth) + "Net" + ")" * (levels - depth)
        code.append(
            f"abbrev {name} : {ty}\n{name} = record {{ row = {x + 8}; col = {y + 8}; next = λ z. {dispatch(edges)} }}\n"
        )
        return name

    root = node(pool, 0)
    code.append(f"abbrev tree : Tree\ntree = {root}\n")
    if set(representatives) != set(pool):
        raise ValueError("incomplete tree")
    return "".join(code), representatives


def project(pool, budget=3, *, negative=False, choose=minimax, levels=3):
    tree, reps = compile_tree(pool, budget, choose=choose, levels=levels)
    prelude = PRELUDE
    if levels != 3:
        ty, call = "Net", "t"
        for _ in range(levels):
            ty, call = f"Step ({ty})", f"ask ({call}) f"
        start = PRELUDE.index("Tree = ")
        end = PRELUDE.index("abbrev Agrees")
        prelude = (
            PRELUDE[:start]
            + f"""Tree = {ty}

abbrev recover : Tree → Net → Net
recover t f = {call}

"""
            + PRELUDE[end:]
        )
    terms = [prelude, tree]
    if negative:
        # Require a real discrepancy, not merely two weight encodings.
        targets = [
            w
            for w in pool
            if any(forward(w, *xy) != forward(reps[w], *xy) for xy in GRID)
        ]
        if not targets:
            raise ValueError("no behavioral counterexample")
        targets = targets[:1]
    else:
        targets = pool
    for i, w in enumerate(targets):
        rep = pool.index(reps[w])
        terms.append(f"""
abbrev source{i} : Net
source{i} u v = {reference(w)}
result{i} : Agrees (recover tree source{i}) source{i}
result{i} = certify tree source{i} leaf{rep} refl refl
""")
    return "".join(terms)


def collision(pool):
    """Prove that the first two actual answers can hide different behaviors."""
    tree, reps = compile_tree(pool, 2)
    for w, rep in reps.items():
        if w == rep:
            continue
        for x, y in GRID:
            if forward(w, x, y) != forward(rep, x, y):
                return (
                    PRELUDE
                    + tree
                    + f"""
abbrev leftNet : Net
leftNet u v = {reference(w)}
abbrev rightNet : Net
rightNet u v = {reference(rep)}
abbrev answer : {{A : Type 0}} → Step A → Net → ℕ
answer t f = f (t.row % 17) (t.col % 17)
sameFirst : answer tree leftNet ≡ answer tree rightNet
sameFirst = refl
sameSecond : answer (ask tree leftNet) leftNet ≡ answer (ask tree rightNet) rightNet
sameSecond = refl
sameRecovery : recover tree leftNet ≡ recover tree rightNet
sameRecovery = refl
different : eqb (leftNet {x + 8} {y + 8}) (rightNet {x + 8} {y + 8}) ≡ false
different = refl
"""
                )
    return None


def public_pool():
    case = json.loads(Path("ollo/practice.json").read_text())
    case["visible"].sort(key=lambda row: row[2] != row[3])
    return candidates(case["base"], case["edits"], visible(case)[:START])


def pools(repo):
    for case in benchmark(repo):
        rows = visible(case)
        pool = candidates(case["base"], case["edits"], rows[:START])
        if filter_rows(pool, rows) != [tuple(case["target"])]:
            raise ValueError("twelve-row control")
        if len(pool) > 1:
            yield case["split"], pool


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ollo", type=Path)
    args = parser.parse_args()
    smoke = public_pool()
    check(project(smoke, 0, negative=True), header="", reject=True)
    inputs = list(pools(args.ollo)) if args.ollo else [("public", smoke)]
    totals = defaultdict(Counter)
    digest = hashlib.sha256()
    elapsed = 0
    rejected = 0
    collision_digest = None
    for split, pool in inputs:
        if args.ollo:
            witness = collision(pool)
            if witness is not None:
                elapsed += check(witness, header="")
                collision_digest = hashlib.sha256(witness.encode()).hexdigest()
                check(project(pool, 2, negative=True), header="", reject=True)
                rejected += 1
        body = project(pool)
        elapsed += check(body, header="")
        digest.update(body.encode())
        totals[split].update(pools=1, assignments=len(pool))
    if args.ollo and (
        rejected != 1
        or totals
        != {
            "practice": {"pools": 47, "assignments": 953},
            "evaluation": {"pools": 50, "assignments": 1891},
        }
    ):
        raise ValueError("coverage drift")
    print(
        json.dumps(
            {
                "suite": DIGEST if args.ollo else "public fixture",
                "ollo": REV,
                "rattle": Path("repair/revision").read_text().strip(),
                "checked": totals,
                "two_query_rejections": rejected,
                "collision_sha256": collision_digest,
                "proof_sha256": digest.hexdigest(),
                "checker_seconds": round(elapsed, 3),
            },
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
