"""Independent signed oracle and matched trials for two hidden layers."""

import hashlib
import json
import random
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

from solver.run import BINARY
from solver.scale import GRID

VALLEY = [-3, 0, 2, 0, 0, 0, 1, 0, -2, -1, 0, 2, 1, 1, 0]


def evaluate(w, x, y):
    h = max(0, w[0] * x + w[1] * y + w[2])
    g = max(0, w[3] * x + w[4] * y + w[5])
    a = max(0, w[6] * h + w[7] * g + w[8])
    b = max(0, w[9] * h + w[10] * g + w[11])
    return w[12] * a + w[13] * b + w[14]


def candidates(base):
    for j, old in enumerate(base):
        for k in range(-3, 4):
            if k != old:
                yield {"index": j, "shifted": k + 3}, base[:j] + [k] + base[j + 1 :]


def compare(binary, path, base, rows):
    expected, patch = next(
        (
            (code, w)
            for code, w in candidates(base)
            if all(evaluate(w, x, y) == z for x, y, z in rows)
        ),
        (None, None),
    )
    path.write_text(json.dumps({"base": base, "edits": 1, "rows": rows}))
    result = subprocess.run(
        [binary, "deep", path],
        check=True,
        capture_output=True,
        timeout=10,
        cwd=path.parent,
        env={},
    )
    if result.stderr or json.loads(result.stdout) != expected:
        raise ValueError((base, rows, expected, result.stdout))
    return patch


def invalid(binary, path):
    good = {"base": VALLEY, "edits": 1, "rows": [[1, 0, 1]]}
    for key, value in [
        ("base", VALLEY[:-1]),
        ("base", VALLEY + [0]),
        ("base", [4] * 15),
        ("edits", 2),
        ("rows", [[8, 8, 1858]]),
        ("rows", [[0, 0, -1858]]),
    ]:
        path.write_text(json.dumps({**good, key: value}))
        result = subprocess.run(
            [binary, "deep", path],
            check=False,
            capture_output=True,
            timeout=10,
            cwd=path.parent,
            env={},
        )
        if result.returncode == 0 or result.stdout:
            raise ValueError("accepted invalid request")


def trials(seed=410):
    rng = random.Random(seed)
    for _ in range(20):
        for index in range(15):
            target = [rng.randint(-3, 3) for _ in range(15)]
            base = target.copy()
            base[index] = rng.choice([i for i in range(-3, 4) if i != target[index]])
            yield target, base, rng.sample(GRID, len(GRID))


def controls(binary, path):
    first = compare(binary, path, VALLEY, [[1, 0, 1]])
    second = compare(binary, path, VALLEY, [[1, 0, 1], [3, 0, 3]])
    if first != [-1, *VALLEY[1:]] or second != [1, *VALLEY[1:]]:
        raise ValueError("wrong valley solution")
    for sign in [-1, 1]:
        target = [3] * 12 + [3 * sign] * 3
        base = target[:-1] + [0]
        if compare(binary, path, base, [[8, 8, 1857 * sign]]) != target:
            raise ValueError("wrong boundary solution")
    for rows in [[[0, 0, 0], [0, 0, 1]], [[8, 8, 1857]]]:
        if compare(binary, path, [0] * 15, rows) is not None:
            raise ValueError("unexpected repair")


def run(binary, path):
    controls(binary, path)
    invalid(binary, path)
    results = {count: Counter() for count in (1, 17, 289)}
    regression = None
    for trial, (target, base, points) in enumerate(trials()):
        rows = [(x, y, evaluate(target, x, y)) for x, y in points]
        silent = all(evaluate(base, x, y) == z for x, y, z in rows)
        for count, stats in results.items():
            patch = compare(binary, path, base, rows[:count])
            if patch is None:
                raise ValueError("planted repair missed")
            prefix = "silent" if silent else "visible"
            stats[prefix] += 1
            exact = patch == target
            equivalent = all(evaluate(patch, x, y) == z for x, y, z in rows)
            stats[prefix + "_exact"] += exact
            stats[prefix + "_grid_match"] += equivalent
            fits = all(evaluate(base, x, y) == z for x, y, z in rows[:count])
            stats[prefix + "_base_fits_sample"] += fits
            # A paired offline policy. The executable still requires one edit.
            stats[prefix + "_skip_if_fit_grid_match"] += silent if fits else equivalent
            if count == 17 and silent and not equivalent and regression is None:
                x, y, z = next(
                    row for row in rows[count:] if evaluate(patch, *row[:2]) != row[2]
                )
                regression = {
                    "trial": trial,
                    "base": base,
                    "patch": patch,
                    "rows": rows[:count],
                    "witness": [x, y, z, evaluate(patch, x, y)],
                }
    return {
        "regression": regression,
        "seed": 410,
        "binary_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
        "rattle": Path("repair/revision").read_text().strip(),
        "controls": 6,
        "invalid_rejected": 6,
        "by_observations": results,
    }


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(run(BINARY.resolve(), Path(tmp) / "request"), indent=2))
