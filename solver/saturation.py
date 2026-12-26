"""Finite expansion of the grid study with two fixed-weight controls."""

import argparse
import json
import subprocess
import tempfile
from functools import cache
from itertools import combinations_with_replacement
from pathlib import Path

from repair.proof import check
from solver import grid_comparison as study
from solver.certificate import vector
from solver.exhaustion import digest

DATA = Path("solver/saturation.json")
CASES = [
    (n, k)
    for k, sides in [
        ("block", (7, 8, 9, 10)),
        ("diagonal", (7, 8)),
        ("center", (6, 8, 10)),
    ]
    for n in sides
]


def minimum(conflicts):
    """Independent subset DP. Each test removes some of the surviving rivals."""
    masks = {}
    for i, d in enumerate(conflicts):
        for p in d:
            masks[p] = masks.get(p, 0) | (1 << i)

    @cache
    def cost(alive):
        if not alive:
            return 0
        i = (alive & -alive).bit_length() - 1
        return 1 + min(cost(alive & ~masks[p]) for p in conflicts[i])

    return cost((1 << len(conflicts)) - 1)


def transfer(record):
    """Retain the 8x8 block certificate at the same physical coordinates."""
    if (record["side"], record["target"]) != (8, "block"):
        raise ValueError("unexpected transfer origin")
    small, _, _ = study.case(8, "block")
    wide, _, _ = study.case(10, "wide")
    plan = sorted(wide.index(small[i]) for i in record["sets"][0])
    return summarize(10, "wide", {"sets": [plan], "rivals": record["rivals"]})


def summarize(n, kind, r):
    grid, labels, _ = study.case(n, kind)
    sets = r["sets"]
    for ids in sets:
        if (
            not ids
            or ids != sorted(set(ids))
            or any(type(i) is not int or not 0 <= i < len(grid) for i in ids)
        ):
            raise ValueError("invalid suite")
    conflicts = sorted([study.support(grid, labels, w) for w in r["rivals"]], key=len)
    if any(not d or any(d.isdisjoint(s) for s in sets) for d in conflicts):
        raise ValueError("uncovered rival")
    if minimum(conflicts) != len(sets[0]):
        raise ValueError("minimum gap")
    if kind == "wide":
        return {"side": n, "target": kind, **r}
    forced = sorted(next(iter(d)) for d in conflicts if len(d) == 1)
    if forced != sorted(set.intersection(*map(set, sets))):
        raise ValueError("essential gap")
    return {"side": n, "target": kind, "essential": forced, **r}


@cache
def threshold_control(n, block):
    """Test the earlier six-point patterns directly on all pairs of cuts."""
    _, labels, _ = study.case(n, "block" if block else "center")
    f = sum(z << i for i, z in enumerate(labels))
    if block:
        a, b = study.offsets(n)
        points = [
            (a - 1, b + 1),
            (a, b - 1),
            (a, b),
            (a + 1, b - 1),
            (a + 1, b),
            (a + 2, b + 1),
        ]
        extras = (1 << (a * n + b + 1)) | (1 << ((a + 1) * n + b + 1))
    else:
        points = [
            (0, 0),
            (0, 1),
            (1, 0),
            (n - 2, n - 1),
            (n - 1, n - 2),
            (n - 1, n - 1),
        ]
        extras = 0
    fixed = sum(1 << (x * n + y) for x, y in points)
    need = {0, extras, *(1 << (x * n + y) for x, y in points)}
    for a, b in combinations_with_replacement(study.cuts(n), 2):
        diff = f ^ (a & b)
        need.discard(diff)
        if diff and not diff & fixed and (not extras or (diff & extras) != extras):
            raise ValueError("threshold upper bound failed")
    if need:
        raise ValueError("missing threshold rivals")
    return len(points) + int(block)


def generate():
    with tempfile.TemporaryDirectory() as tmp:
        binary = Path(tmp) / "search"
        for n, kind in CASES:
            subprocess.run(
                ["rustc", "-O", "-", "-o", binary],
                input=study.source(n, False, kind),
                check=True,
            )
            yield summarize(n, kind, study.discover(binary, n, kind))


def packing(wide, duplicate=False):
    """Each point anywhere in the rectangle detects at most one of these rivals."""
    grid, labels, target = study.case(10, "wide")
    chosen = [w for i, w in enumerate(wide["rivals"]) if i not in (22, 26)]
    if len(chosen) != 27:
        raise ValueError("packing size")
    lines = [
        "from native.Bool use all_below",
        Path("solver/specs/Lib.antt").read_text(),
        f"""abbrev baseline : List ℕ
baseline = {vector(t + 3 for t in target)}
abbrev miss : List ℕ → ℕ → ℕ → ℕ
miss w x y = cond (eqb (deep w x y) (deep baseline x y)) 0 1""",
    ]
    terms = []
    witnesses = []
    for i, w in enumerate(chosen):
        hits = study.support(grid, labels, w).intersection(wide["sets"][0])
        if len(hits) != 1:
            raise ValueError("expected one separating test")
        x, y = grid[next(iter(hits))]
        lines.append(f"abbrev rival{i} : List ℕ\nrival{i} = {vector(t + 3 for t in w)}")
        terms.append(f"miss rival{i} x y")
        witnesses.append(f"eqb (miss rival{i} {x + 8} {y + 8}) 1")
    if duplicate:
        terms.append(terms[0])
    lines.append(
        f"result0 : all_below 17 (λ x. all_below 10 (λ y. leb ({' + '.join(terms)}) 1)) ≡ true\nresult0 = refl"
    )
    lines.append(f"result1 : ({' && '.join(witnesses)}) ≡ true\nresult1 = refl")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--discover", action="store_true")
    mode.add_argument("--exhaust", action="store_true")
    args = parser.parse_args()
    if args.discover:
        print(json.dumps(list(generate())))
        return
    records = json.loads(DATA.read_text())
    wide = transfer(records[1])
    body = study.claims([*records, wide], [*CASES, (10, "wide")], summarize)
    if args.exhaust:
        for (n, kind), r in zip(CASES, records, strict=True):
            study.run_checker(n, [r], [kind])
        study.run_checker(10, [wide], ["wide"])
        return
    print("Side target two-cut minimum ReLU essential ReLU minimum")
    for (n, k), r in zip(CASES, records, strict=True):
        print(
            n,
            k,
            threshold_control(n, k == "block"),
            len(r["essential"]),
            len(r["sets"][0]),
            flush=True,
        )
    print("8x8 block suite on 17x10, lower bound", len(wide["sets"][0]), flush=True)
    check(body, header="")
    print(
        "AnTT and core",
        sum(1 + len(r["rivals"]) for r in [*records, wide]),
        "grids",
        digest(body.encode()),
    )
    check(
        body.replace("≡ true\nresult0", "≡ false\nresult0", 1), header="", reject=True
    )
    print("Rejected false grid claim")
    disjoint = packing(wide)
    check(disjoint, header="")
    print("AnTT and core verified 27 disjoint rivals", digest(disjoint.encode()))
    check(packing(wide, duplicate=True), header="", reject=True)
    print("Rejected duplicated disagreement")


if __name__ == "__main__":
    main()
