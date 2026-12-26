"""Separate the old domain from the choice of an old minimum suite."""

import hashlib
import json
import subprocess
from itertools import combinations
from pathlib import Path

from repair.proof import check
from solver import interval
from solver import minimum_change as study
from solver import plateau as p

DATA = Path("solver/boundary.json")


def theorem():
    src = interval.TERM.read_text() + "\n" + Path("solver/Boundary.antt").read_text()
    check(src, header="")
    print(
        "AnTT and core checked oldFloor and allTransfer",
        hashlib.sha256(src.encode()).hexdigest(),
        flush=True,
    )
    bad = src.replace(
        "legal a n t → forces f g b n t", "legal b n t → forces f g b n t"
    )
    try:
        check(bad, header="")
    except RuntimeError as exc:
        expected = "TypeMismatch: expected type `legal a n t`, but this has type `legal b n t` (in `oldFloor`)"
        if expected not in str(exc).splitlines()[0]:
            raise
        print("Rejected", expected)
    else:
        raise ValueError("missing domain rejection")


def starts(diffs, k):
    """Branch on the first hit of a missed rival to avoid duplicates."""
    ds = sorted(set(diffs), key=lambda d: (d.bit_count(), d))

    def loop(t, exclude):
        d = next((d for d in ds if not d & t), None)
        if d is None:
            if t.bit_count() != k:
                raise ValueError("early minimum drift")
            yield t
        elif t.bit_count() < k:
            for i in p.bits(d & ~exclude):
                yield from loop(t | 1 << i, exclude)
                exclude |= 1 << i

    yield from loop(0, 0)


def complete(ds, kept, left, allowed):
    """Find up to two extra questions that hit every remaining rival."""
    if left == 1:
        for d in ds:
            if not d & kept:
                allowed &= d
                if not allowed:
                    return None
        return kept | (allowed & -allowed) if allowed else None
    first = next((d for d in ds if not d & kept), None)
    if left != 2 or first is None:
        raise ValueError("unexpected deficit")
    for i in p.bits(first & allowed):
        hit = complete(ds, kept | 1 << i, 1, allowed & ~(1 << i))
        if hit is not None:
            return hit
    return None


def bits(ids):
    return sum(1 << i for i in ids)


def solve(case, side, layers):
    code = case["target"]
    target = p.decode(code)
    labels = [p.evaluate(target, *xy) for xy in p.GRID]
    size = side**2
    inside = (1 << size) - 1
    full = (1 << len(labels)) - 1
    k = len(case["suite"])
    old = bits(case["old"])
    best = bits(case["suite"])
    if (
        old.bit_count() != k + 1
        or old & ~inside
        or (best & ~old).bit_count() != case["upper"]
        or case["upper"] != case["lower"]
    ):
        raise ValueError("unexpected starting data")
    early = [p.mask(labels[:size], v) for v in layers[p.SIDES.index(side)]]
    options = list(starts(early, k + 1))
    ds = sorted(
        (p.mask(labels, v) for v in layers[-1]), key=lambda d: (d.bit_count(), d)
    )
    if len(set(options)) != len(options) or any(not d & inside for d in ds):
        raise ValueError("duplicate options or rival invisible early")
    if old not in options or not all(d & best and d & old for d in ds):
        raise ValueError("invalid original suite")
    # Old sufficiency on the final grid implies every early solution
    # transfers. Any rival different on the final grid differs early too.
    outside = (best & ~inside).bit_count()
    if outside not in (1, 2):
        raise ValueError("unexpected boundary cost")
    edge = best
    if outside == 2:
        for keep in combinations(range(size), k - 1):
            hit = complete(ds, bits(keep), 1, full ^ inside)
            if hit is not None:
                edge = hit
                outside = 1
                break
    # Try every smaller addition count from the boundary floor upward.
    origin, final = old, best
    for cost in range(outside, case["upper"]):
        seen = set()
        for start in options:
            for keep in combinations(p.bits(start), k - cost):
                mask = bits(keep)
                if mask in seen:
                    continue
                seen.add(mask)
                hit = complete(ds, mask, cost, full ^ mask)
                if hit is not None:
                    origin, final = start, hit
                    break
            else:
                continue
            break
        if origin != old:
            break

    if (
        origin not in options
        or final.bit_count() != k
        or edge.bit_count() != k
        or (edge & ~inside).bit_count() != outside
        or not outside <= (final & ~origin).bit_count() <= case["upper"]
    ):
        raise ValueError("inconsistent suite costs")

    def ids(mask):
        return list(p.bits(mask))

    for suite in sorted({origin, final, edge}):
        request = " ".join(map(str, [code, suite.bit_count(), *ids(suite)]))
        reply = subprocess.check_output(
            [p.SEARCH, "endpoint"], input=request, text=True
        )
        if interval.counterexample(target, ids(suite), reply.strip()) is not None:
            raise ValueError("failed direct replay")
    row = {
        "batch": case["batch"],
        "index": case["index"],
        "side": side,
        "starts": len(options),
        "fixed": case["upper"],
        "outside": outside,
        "flexible": (final & ~origin).bit_count(),
        "boundary_suite": ids(edge),
        "start": ids(origin),
        "finish": ids(final),
    }
    print(*list(row.values())[:7], flush=True)
    return row


def report(lines):
    cases = json.loads(study.DATA.read_text())
    early = {(r["batch"], r["index"]): r for r in json.loads(interval.DATA.read_text())}
    rows = []
    for r, line in zip(cases, lines, strict=True):
        a = early[r["batch"], r["index"]]
        if a["target_code"] != r["target"] or sorted(a["tests"]) != r["old"]:
            raise ValueError("mismatched case")
        rows.append(solve(r, a["side"], json.loads(line)))
    return rows


if __name__ == "__main__":
    theorem()
    cases = json.loads(study.DATA.read_text())
    request = " ".join(str(c["target"]) for c in cases)
    lines = subprocess.check_output(
        [p.SEARCH, "discover"], input=request, text=True
    ).splitlines()
    print("batch index side starts fixed outside flexible")
    if report(lines) != json.loads(DATA.read_text()):
        raise ValueError("boundary replay drift")
    print("Boundary records matched")
