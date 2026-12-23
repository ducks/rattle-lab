"""Measure full searches on impossible requests within the checked domain."""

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

from solver.run import BINARY

WIDTHS = (5, 9, 13, 41, 101)
GRID = tuple(itertools.product(range(-8, 9), repeat=2))


def workload(weights, budget, count):
    """All-zero base. Even two edits give magnitude at most 72."""
    if weights not in WIDTHS or budget not in (1, 2) or not 1 <= count <= len(GRID):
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


def measure(binary, repeats=7):
    cases = list(itertools.product(WIDTHS, (1, 2), (1, 17, 289)))
    samples = {case: [] for case in cases}
    peak = {}
    rng = random.Random(410)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "request"
        for trial in range(repeats + 1):
            order = cases.copy()
            rng.shuffle(order)
            for case in order:
                request = json.dumps(workload(*case))
                expected = {"status": "no_solution", "observations": case[2]}
                if not trial:
                    # Keep the memory probe out of wall time measurements.
                    path.write_text(request)
                    run = subprocess.run(
                        ["time", "-f", "%M", binary, "repair", path],
                        cwd=tmp,
                        check=True,
                        capture_output=True,
                        timeout=15,
                    )
                    if json.loads(run.stdout) != expected:
                        raise ValueError(f"unexpected solution for {case}")
                    peak[case] = int(run.stderr) or None
                else:
                    path.write_text(request)
                    start = time.perf_counter_ns()
                    run = subprocess.run(
                        [binary, "repair", path],
                        env={},
                        cwd=tmp,
                        check=True,
                        capture_output=True,
                        timeout=15,
                    )
                    samples[case].append(time.perf_counter_ns() - start)
                    if run.stderr or json.loads(run.stdout) != expected:
                        raise ValueError(f"unexpected output for {case}")
    return {
        "binary_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
        "repeats": repeats,
        "seed": 410,
        "cases": [
            {
                "weights": w,
                "edits": b,
                "rows": n,
                **sizes(w, b),
                "median_us": statistics.median(samples[w, b, n]) / 1000,
                "peak_rss_kib": peak[w, b, n],
                "wall_ns": samples[w, b, n],
            }
            for w, b, n in cases
        ],
    }


if __name__ == "__main__":
    print(json.dumps(measure(BINARY.resolve()), indent=2))
