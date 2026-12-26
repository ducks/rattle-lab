"""Measure full misses and optional paired comparisons in the checked domain."""

import argparse
import hashlib
import itertools
import json
import math
import random
import statistics
import subprocess
import tempfile
import time
from pathlib import Path

from ollo.forward import forward
from solver.run import BINARY

WIDTHS = (5, 9, 13, 41, 101)
LARGE_WIDTHS = (101, 401, 1001)
GRID = tuple(itertools.product(range(-8, 9), repeat=2))


def workload(weights, budget, count):
    """All-zero base. Even two edits give magnitude at most 72."""
    if (
        weights not in WIDTHS + LARGE_WIDTHS
        or budget not in (1, 2)
        or not 1 <= count <= len(GRID)
    ):
        raise ValueError("outside solver domain")
    return {
        "base": [0] * weights,
        "edits": budget,
        "rows": [[x, y, 462] for x, y in GRID[:count]],
    }


def sizes(weights, budget):
    pairs = math.comb(weights, 2) if budget == 2 else 0
    return {
        "branches": weights + 6 * pairs,
        "candidate_patches": 6 * weights + 36 * pairs,
    }


def scenario(weights, budget, count, kind):
    request = workload(weights, budget, count)
    if kind == "miss":
        return request, {"status": "no_solution", "observations": count}
    if kind == "first":
        target = [-3] + [0] * (weights - 1)
        changed = [0]
    elif kind == "last" and budget == 2 and count == len(GRID):
        target = [3] * weights
        changed = [weights - 2, weights - 1]
        request["base"] = target[:-2] + [0, 0]
    else:
        raise ValueError("unknown or underconstrained workload")
    request["rows"] = [[x, y, forward(target, x, y)] for x, y in GRID[:count]]
    return request, {
        "status": "fits_observations",
        "observations": count,
        "patch": target,
        "changed": changed,
    }


def observe(binary, path, expected, probe):
    cmd = [binary, "repair", path]
    if probe:
        cmd = ["time", "-f", "%M", *cmd]
    start = time.perf_counter_ns()
    run = subprocess.run(
        cmd,
        env=None if probe else {},
        cwd=path.parent,
        check=True,
        capture_output=True,
        timeout=180,
    )
    elapsed = time.perf_counter_ns() - start
    if json.loads(run.stdout) != expected or (not probe and run.stderr):
        raise ValueError(f"unexpected output from {binary}")
    return (int(run.stderr) or None) if probe else elapsed


def measure(binary, repeats=7, baseline=None, thousand=False):
    widths = LARGE_WIDTHS if thousand else WIDTHS
    cases = list(itertools.product(widths, (1, 2), (1, 17, 289), ("miss",)))
    programs = {"current": binary}
    if baseline:
        programs["baseline"] = baseline
    if baseline or thousand:
        cases.extend((widths[-1], 2, len(GRID), kind) for kind in ("first", "last"))
    samples = {(name, case): [] for name in programs for case in cases}
    peak = {}
    rng = random.Random(410)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "request"
        for trial in range(repeats + 1):
            order = cases.copy()
            rng.shuffle(order)
            for case in order:
                request, expected = scenario(*case)
                path.write_text(json.dumps(request))
                pair = list(programs)
                rng.shuffle(pair)
                for name in pair:
                    value = observe(programs[name], path, expected, probe=not trial)
                    if trial:
                        samples[name, case].append(value)
                    else:
                        peak[name, case] = value
    results = []
    for case in cases:
        w, b, n, kind = case
        row = {"weights": w, "edits": b, "rows": n, "scenario": kind}
        if kind == "miss":
            row.update(sizes(w, b))
        for name in programs:
            times = samples[name, case]
            prefix = "" if name == "current" else "baseline_"
            row[prefix + "median_us"] = statistics.median(times) / 1000
            row[prefix + "peak_rss_kib"] = peak[name, case]
            row[prefix + "wall_ns"] = times
        if baseline:
            row["speedup"] = round(row["baseline_median_us"] / row["median_us"], 3)
        results.append(row)
    report = {
        "binary_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
        "repeats": repeats,
        "seed": 410,
        "cases": results,
    }
    if baseline:
        report["baseline_sha256"] = hashlib.sha256(baseline.read_bytes()).hexdigest()
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--thousand", action="store_true")
    group.add_argument(
        "--baseline",
        type=Path,
        help="Run both binaries on identical requests in shuffled order.",
    )
    args = parser.parse_args()
    before = args.baseline.resolve(strict=True) if args.baseline else None
    print(
        json.dumps(
            measure(
                BINARY.resolve(),
                repeats=3 if args.thousand else 7,
                baseline=before,
                thousand=args.thousand,
            ),
            indent=2,
        )
    )
