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


def encode(base, budget, rows):
    payload = bytearray()
    supports = {}
    for prefix, j in branches(tuple(base), budget):
        for row in rows:
            payload.extend(RECORD.pack(*constraint(normalize(prefix, j, row))))
        supports[len(payload) // RECORD.size] = (prefix, j)
        payload.extend(RECORD.pack(64 + prefix[j] + 3, 0, 0))
    if len(payload) > 1000000 * RECORD.size:
        raise ValueError("stream too long")
    return payload, supports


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


def compare(binary, path, base, budget, rows):
    payload, supports = encode(base, budget, rows)
    actual = decode(invoke(binary, path, payload), supports)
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
        # Force the final branch to be considered on the maximum input size.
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
