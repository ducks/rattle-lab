"""Translate normalized sections, run the linked solver and compare patch identities."""

import argparse
import hashlib
import json
import struct
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

from ollo.forward import forward
from repair.completeness import normalize
from repair.inverse import branches, solve
from repair.run import GRID, benchmark, visible
from repair.synthesis import fixture

RECORD = struct.Struct("<BHH")


def constraint(row):
    slope, lo, end = unbounded_constraint(row)
    return slope, min(lo, 65535), min(end, 65535)


def unbounded_constraint(row):
    """Reduce a normalized equality to low <= a*k < end, without solving for k."""
    up, plus, a, b, c, d, e, label = row
    slope = d * a
    offset = d * (b - c)
    desired = label - e if plus else e - label
    if not 0 <= slope < 64:
        raise ValueError("slope out of range")
    if desired < 0:
        return slope, 0, 0
    if desired == 0:
        if up:
            return slope, 0, max(0, 1 - offset)
        return slope, max(0, offset), 6 * slope + 1
    rhs = desired - offset if up else offset - desired
    return slope, max(0, rhs), max(0, rhs + 1)


MAX_RECORDS = 1_000_000
MAX_UNITS = 250


def label_limit(weights):
    if weights < 5 or weights > 4 * MAX_UNITS + 1 or weights % 4 != 1:
        raise ValueError("expected one to 250 units")
    return max(462, 153 * (weights // 4) + 3)


def batches(base, budget, rows, limit=MAX_RECORDS):
    """Never split a branch. Marker positions are local to the current file."""
    size = len(rows) + 1
    if not size <= limit <= MAX_RECORDS:
        raise ValueError("invalid batch size")
    payload = bytearray()
    supports = {}
    for prefix, j in branches(tuple(base), budget):
        if len(payload) // RECORD.size + size > limit:
            yield payload, supports
            payload, supports = bytearray(), {}
        for row in rows:
            payload.extend(RECORD.pack(*constraint(normalize(prefix, j, row))))
        supports[len(payload) // RECORD.size] = (prefix, j)
        payload.extend(RECORD.pack(64 + prefix[j] + 3, 0, 0))
    yield payload, supports


def encode(base, budget, rows):
    """Single-file API for callers that need the complete stream."""
    chunks = batches(base, budget, rows)
    first = next(chunks)
    if next(chunks, None) is not None:
        raise ValueError("stream too long")
    return first


def raw_search(binary, path, base, budget, rows, limit=MAX_RECORDS):
    for payload, supports in batches(base, budget, rows, limit):
        patch = decode(invoke(binary, path, payload), supports)
        if patch is not None:
            return patch
    return None


def invoke(binary, path, payload):
    path.write_bytes(payload)
    p = subprocess.run([binary, path], capture_output=True, check=True, timeout=10)
    answer = int(p.stdout)
    if p.stderr or p.stdout != f"{answer}\n".encode() or answer < 0:
        raise ValueError("unexpected output")
    return answer


def decode(result, supports):
    if result == 0:
        return None
    index, k = divmod(result - 1, 8)
    prefix, j = supports[index]
    if k > 6 or k == prefix[j] + 3:
        raise ValueError("illegal free coordinate")
    return (*prefix[:j], k - 3, *prefix[j + 1 :])


def native(binary, path, request, valid=True):
    path.write_text(request)
    result = subprocess.run(
        [binary, "repair", path],
        check=False,
        env={},
        cwd=path.parent,
        capture_output=True,
        timeout=10,
    )
    if not valid:
        if not result.returncode or result.stdout:
            raise ValueError(f"accepted invalid input {request[:120]}")
        return
    result.check_returncode()
    if result.stderr:
        raise ValueError(result.stderr)
    return json.loads(result.stdout)


def invalid_requests():
    good = Path("solver/example.json").read_text()
    yield good + "null"
    yield good[:-3]
    yield good.replace('"base"', '" base"')
    yield good.replace('"edits"', '"edits": 1, "edits"')
    yield good.replace("-2", "-02")
    for key, value in [
        ("base", [0] * 6),
        ("base", [0] * 1005),
        ("base", [0] * 4 + [-4]),
        ("edits", 0),
        ("edits", 3),
        ("edits", True),
        ("rows", []),
        ("rows", [[0, 0, 0]] * 290),
        ("rows", [[9, 0, 0]]),
        ("rows", [[0, -8, -463]]),
        ("rows", [[0, 0]]),
    ]:
        yield json.dumps({**json.loads(good), key: value})


def mixed_replay(binary, path, totals):
    # Only the harness knows the undamaged parameters and the other 272 labels.
    sample = Path("solver/wide.json").read_text()
    request = json.loads(sample)
    base = request["base"]
    target = base.copy()
    target[17], target[95] = -1, -3
    rows = request["rows"]
    if any(forward(target, x, y) != z for x, y, z in rows):
        raise ValueError("inconsistent wide example")
    result = native(binary, path, sample)
    if result != {
        "status": "fits_observations",
        "observations": 17,
        "changed": [17, 95],
        "patch": target,
    }:
        raise ValueError("unexpected wide patch")
    if raw_search(binary, path, base, 2, rows) != tuple(target):
        raise ValueError("unexpected raw patch")
    # An edit inside a unit with zero output multiplier is unobservable.
    silent = target.copy()
    silent[13] = 1
    silent[95] = 0
    other = native(binary, path, json.dumps({**request, "base": silent}))
    if other["changed"] != [95] or other["patch"][13] != 1:
        raise ValueError("silent parameter was rewritten")
    for xy in GRID:
        expected = forward(target, *xy)
        if any(forward(p, *xy) != expected for p in [result["patch"], other["patch"]]):
            raise ValueError("off-sample mismatch")
    totals["mixed_grid_matches"] = len(GRID) * 2
    totals["mixed_initial_errors"] = sum(
        forward(base, *xy) != forward(target, *xy) for xy in GRID
    )


def wide_replay(binary, path, totals):
    mixed_replay(binary, path, totals)
    # At (8,8) an extremal output requires every contribution and bias
    # to attain its bound. This forces the last multiplier and bias.
    for units in (4, 10, 25, 250):
        width = 4 * units + 1
        for sign in (-1, 1):
            target = (3, 3, 3, 3 * sign) * units + (3 * sign,)
            base = target[:-2] + (0, 0)
            rows = [(8, 8, forward(target, 8, 8))]
            if rows[0][2] != sign * label_limit(width):
                raise ValueError("wrong extremum")
            for budget in (1, 2):
                expected = target if budget == 2 else None
                # Exercise marker rebasing even on the small one-row fixtures.
                if (units < 250 or budget == 1) and raw_search(
                    binary, path, base, budget, rows, 4096
                ) != expected:
                    raise ValueError("wide raw repair mismatch")
                result = native(
                    binary,
                    path,
                    json.dumps({"base": base, "edits": budget, "rows": rows}),
                )
                want = {"observations": 1, "status": "no_solution"}
                if expected is not None:
                    want.update(
                        status="fits_observations",
                        patch=list(expected),
                        changed=[width - 2, width - 1],
                    )
                if result != want:
                    raise ValueError(f"wide native mismatch at {width} weights")
                totals["wide_repairs" if expected else "wide_misses"] += 1
            if sign == 1 and units in (10, 25):
                grid = [(x, y, forward(target, x, y)) for x, y in GRID]
                request = json.dumps({"base": base, "edits": 2, "rows": grid})
                full = native(binary, path, request)
                if full != {**want, "observations": len(GRID)}:
                    raise ValueError("full-grid repair mismatch")
                if units == 10 and raw_search(binary, path, base, 2, grid) != target:
                    raise ValueError("multi-file comparison mismatch")
                totals["wide_grid_repairs"] += 1
            bad = {
                "base": base,
                "edits": 2,
                "rows": [[8, 8, sign * (label_limit(width) + 1)]],
            }
            native(binary, path, json.dumps(bad), valid=False)
            totals["invalid_rejected"] += 1

    # The bias band starts at 65536. Wrapping would accept k=0.
    base = (3, 3, 3, -3) * 250 + (-2,)
    rows = [(8, 8, 27283)]
    request = json.dumps({"base": base, "edits": 1, "rows": rows})
    if raw_search(binary, path, base, 1, rows) is not None or native(
        binary, path, request
    ) != {"observations": 1, "status": "no_solution"}:
        raise ValueError("wrapped threshold accepted")
    totals["overflow_misses"] += 1


def compare(binary, path, base, budget, rows):
    actual = raw_search(binary, path, base, budget, rows)
    try:
        expected = solve(base, budget, rows).patch
    except ValueError as error:
        if str(error) != "no consistent edit":
            raise
        expected = None
    if actual != expected:
        raise ValueError("patch mismatch")
    request = json.dumps({"rows": rows, "edits": budget, "base": base})
    expected_json = {"status": "no_solution", "observations": len(rows)}
    if expected is not None:
        expected_json.update(
            status="fits_observations",
            patch=list(expected),
            changed=[i for i, w in enumerate(base) if w != expected[i]],
        )
    if native(binary, path, request) != expected_json:
        raise ValueError(f"standalone mismatch for {request}")
    return actual


def replay(binary, cases):
    binary = binary.resolve()
    totals = Counter()
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "input"
        for bad in invalid_requests():
            native(binary, path, bad, valid=False)
            totals["invalid_rejected"] += 1
        sample = Path("solver/example.json").read_text()
        if native(binary, path, sample).get("patch") != [-2, 2, -1, -3, 2]:
            raise ValueError("public JSON mismatch")
        wide_replay(binary, path, totals)
        # Keep the original maximum-size regression.
        compare(binary, path, (3,) * 13, 2, [(8, 8, 462)] * 289)
        for case in cases:
            rows = visible(case)[:3]
            while True:
                patch = compare(binary, path, case["base"], case["edits"], rows)
                if patch is None or any(forward(patch, x, y) != z for x, y, z in rows):
                    raise ValueError("failed visible contract")
                totals["binary_guesses"] += 1
                totals["standalone_guesses"] += 1
                goal = case["target"]
                miss = next(
                    (xy for xy in GRID if forward(patch, *xy) != forward(goal, *xy)),
                    None,
                )
                if miss is None:
                    totals["solved"] += 1
                    break
                rows.append((*miss, forward(goal, *miss)))
        for base, budget, rows in [
            ((0,) * 5, 1, [(0, 0, 0), (1, 0, 9)]),
            ((0,) * 5, 2, [(0, 0, 0), (0, 0, 1)]),
            ((3, 3, 3, 3) * 3 + (3,), 2, [(8, 8, 462)]),
        ]:
            if compare(binary, path, base, budget, rows) is not None:
                raise ValueError("accepted impossible task")
            totals["impossible"] += 1
        if invoke(binary, path, b"") != 0:
            raise ValueError("empty stream")
    return dict(totals, binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("binary", type=Path)
    parser.add_argument("--ollo", type=Path)
    args = parser.parse_args()
    print(
        json.dumps(
            replay(args.binary, benchmark(args.ollo) if args.ollo else [fixture()]),
            sort_keys=True,
        )
    )
