"""Small finite contracts. All coordinates and weights are signed integers."""

import json
import math
from itertools import combinations, product
from pathlib import Path

from ollo.forward import forward
from solver.deep import evaluate as deep

SOURCE = Path("controlled/contracts.json")
VALUES = range(-3, 4)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def vector(values, n):
    require(type(values) is list and len(values) == n, "architecture")
    require(all(type(v) is int and v in VALUES for v in values), "scalar range or type")


def contracts():
    doc = json.loads(SOURCE.read_text())
    require(doc["schema_version"] == 1, "schema")
    items = doc["experiments"]
    require(
        [c["id"] for c in items] == [f"CP-{i:03}" for i in range(1, 7)],
        "experiment IDs",
    )
    for c in items:
        n = len(doc["layouts"][c["layout"]])
        require(n == (15 if c["layout"] == "deep" else 5), "layout")
        vector(c["base"], n)
        require(type(c["radius"]) is int and 1 <= c["radius"] <= 8, "domain")
        allowed = c["allowed"]
        require(
            all(type(i) is int and 0 <= i < n for i in allowed)
            and sorted(set(allowed)) == allowed,
            "locations",
        )
        require(
            type(c["budget"]) is int and 1 <= c["budget"] <= min(2, len(allowed)),
            "budget",
        )
        for k in ("witness", "control"):
            if k in c:
                patch(c, c[k])
    fixture = json.loads(Path("ollo/practice.json").read_text())
    for c in items[:2]:
        require(
            c["base"] == fixture["base"]
            and c["witness"] == fixture["target"]
            and c["radius"] == 8,
            "Ollo binding",
        )
    return items


def apply(c, writes):
    result = c["base"].copy()
    seen = set()
    for i, v in writes:
        require(type(i) is int and i in c["allowed"], "location")
        require(i not in seen, "duplicate")
        require(type(v) is int and v in VALUES, "scalar range or type")
        require(v != result[i], "no-op")
        result[i] = v
        seen.add(i)
    require(0 < len(seen) <= c["budget"], "budget")
    return result


def patch(c, w):
    vector(w, len(c["base"]))
    edits = [[i, v] for i, v in enumerate(w) if c["base"][i] != v]
    require(apply(c, edits) == w, "patch mismatch")
    return edits


def target(c, x, y):
    return {
        "gap": max(0, 6 * (y - x) - 3),
        "absolute": abs(x),
        "shift": max(0, x + 1),
        "double": max(0, 2 * x + 2),
    }[c["oracle"]]


def oracle(c, w, x, y):
    if c["layout"] == "deep":
        # Independent composition specialized to the two editable positions.
        require(
            w[1:12] == [0, 0, -1, 0, 0, 1, 0, 0, 0, 1, 0] and w[13:] == [1, 0],
            "deep constants",
        )
        return w[12] * max(0, w[0] * x) + max(0, -x)
    a, b, d, s, t = w
    z = a * x + b * y + d
    raw = t if z <= 0 else t + s * z
    return 2 - raw if c["oracle"] == "gap" else raw


def value(c, w, x, y):
    if c["layout"] == "deep":
        actual = deep(w, x, y)
    else:
        actual = forward(w, x, y)
        if c["oracle"] == "gap":
            actual = 2 - actual
    require(actual == oracle(c, w, x, y), "reference mismatch")
    return actual


def partition(c):
    r = c["radius"]
    h = c.get("heldout_radius", r)
    rows = []
    for x, y in product(range(-h, h + 1), repeat=2):
        old = value(c, c["base"], x, y)
        want = target(c, x, y)
        group = (
            "heldout"
            if max(abs(x), abs(y)) > r
            else "preserve"
            if old == want
            else "repair"
        )
        rows.append([x, y, old, want, group])
    return rows


def evaluate(c, rows, w):
    edits = patch(c, w)
    observed = []
    failed = []
    counts = {k: [0, 0] for k in ("repair", "preserve", "heldout")}
    for x, y, old, want, group in rows:
        actual = value(c, w, x, y)
        ok = actual == want
        counts[group][0] += int(ok)
        counts[group][1] += 1
        observed.append([x, y, old, want, group, actual, ok])
        if not ok and group != "heldout":
            failed.append(observed[-1])
    return {
        "vector": w,
        "edits": edits,
        "l1": sum(abs(v - c["base"][i]) for i, v in edits),
        "counts": counts,
        "valid": not failed,
        "counterexample": next(iter(failed), None),
    }, observed


def candidates(c):
    for n in range(1, c["budget"] + 1):
        for ix in combinations(c["allowed"], n):
            for vals in product(
                *[[v for v in VALUES if v != c["base"][j]] for j in ix]
            ):
                yield apply(c, zip(ix, vals, strict=True))


def rank(item):
    return len(item["edits"]), item["l1"], item["vector"]


def search(c, rows, cap=None):
    total = sum(
        math.comb(len(c["allowed"]), n) * 6**n for n in range(1, c["budget"] + 1)
    )
    attempts = []
    for w in candidates(c):
        if cap is not None and len(attempts) >= cap:
            break
        attempts.append(evaluate(c, rows, w)[0])
    feasible = sorted((a for a in attempts if a["valid"]), key=rank)
    return {
        "status": "SAT"
        if feasible
        else "UNSAT"
        if len(attempts) == total
        else "UNKNOWN",
        "space": total,
        "attempted": len(attempts),
        "feasible": len(feasible),
        "best": feasible[0] if feasible else None,
    }, attempts


def replay(c, rows, certificate, attempts):
    # Independently produce every possible vector by filling allowed slots.
    require(rows == partition(c), "incomplete domain")
    active = c["allowed"]
    expected = set()
    for vals in product(VALUES, repeat=len(active)):
        w = c["base"].copy()
        for j, v in zip(active, vals, strict=True):
            w[j] = v
        if 0 < sum(a != b for a, b in zip(w, c["base"], strict=True)) <= c["budget"]:
            expected.add(tuple(w))
    require(
        len(expected) == len(attempts)
        and expected == {tuple(a["vector"]) for a in attempts},
        "incomplete certificate",
    )
    valid = []
    for item in attempts:
        w = item["vector"]
        failures = [
            [x, y]
            for x, y, _, want, g in rows
            if g != "heldout" and oracle(c, w, x, y) != want
        ]
        require(item["valid"] == (not failures), "certificate verdict")
        if failures:
            require(item["counterexample"][:2] == failures[0], "counterexample")
        else:
            valid.append(item)
        require(evaluate(c, rows, w)[0] == item, "certificate accounting")
    require(
        certificate
        == {
            "status": "SAT" if valid else "UNSAT",
            "space": len(expected),
            "attempted": len(expected),
            "feasible": len(valid),
            "best": min(valid, key=rank, default=None),
        },
        "false certificate",
    )


def validate_rows(c, rows):
    seen = {}
    for x, y, old, want, group in rows:
        point = (x, y)
        if point in seen:
            require(seen[point] == want, "contradictory labels")
            raise ValueError("duplicate point")
        seen[point] = want
    require(rows == partition(c), "incomplete or changed domain")


def solve(c, rows, cap=None):
    try:
        validate_rows(c, rows)
    except ValueError as error:
        return {"status": "INVALID", "reason": str(error)}
    return search(c, rows, cap)[0]
