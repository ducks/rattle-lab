"""Compare two label acquisition rules with the same candidate and stopping rules."""

import hashlib
import json
import math
import statistics
import tempfile
from pathlib import Path

from solver.adaptive import (
    GRID,
    INDEX,
    behaviors,
    distinguish,
    observe,
    outputs,
    regression,
)
from solver.deep import compare, evaluate, trials
from solver.run import BINARY

SEEDS = (411, 412, 413)
CAPS = (1, 3, 5, 10, 17, 289)


def query(groups, oracle, order=None):
    pool = list(groups)
    rows = []
    while len(pool) > 1:
        i = distinguish(pool) if order is None else INDEX[order[len(rows)]]
        x, y = GRID[i]
        z = oracle(x, y)
        rows.append([x, y, z])
        pool = observe(pool, i, z)
        if not pool:
            raise ValueError("oracle outside candidate model")
    return groups[pool[0]], rows


def summary(costs):
    return {
        "resolved": {cap: sum(cost <= cap for cost in costs) for cap in CAPS},
        "mean": round(statistics.mean(costs), 3),
        "median": statistics.median(costs),
        "p95": sorted(costs)[math.ceil(len(costs) * 0.95) - 1],
        "max": max(costs),
    }


def run(binary, path):
    adaptive = []
    random = []
    seeds = {}
    kept = exact = 0
    digest = hashlib.sha256()
    hardest = None
    for seed in SEEDS:
        start = len(adaptive)
        for trial, (target, base, points) in enumerate(trials(seed)):
            groups = behaviors(base)

            def oracle(x, y, w=target):
                return evaluate(w, x, y)

            patch, asked = query(groups, oracle)
            other, shuffled = query(groups, oracle, points)
            if patch != other or outputs(patch) != outputs(target):
                raise ValueError("wrong resolution")
            if patch != base:
                for rows in [asked, shuffled]:
                    if compare(binary, path, base, rows) != patch:
                        raise ValueError("Rattle disagrees with resolution")
            kept += patch == base
            exact += patch == target
            if not adaptive or len(asked) > max(adaptive):
                hardest = {"seed": seed, "trial": trial, "rows": asked}
            adaptive.append(len(asked))
            random.append(len(shuffled))
            digest.update(
                json.dumps([seed, trial, base, target, asked, shuffled, patch]).encode()
            )
        seeds[seed] = {
            "adaptive": summary(adaptive[start:]),
            "random": summary(random[start:]),
        }
    return {
        "rattle": Path("repair/revision").read_text().strip(),
        "binary_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
        "transcripts_sha256": digest.hexdigest(),
        "regression_extra": regression(),
        "networks": len(adaptive),
        "kept": kept,
        "exact_weights": exact,
        "rattle_checks": 2 * (len(adaptive) - kept),
        "adaptive": summary(adaptive),
        "random": summary(random),
        "adaptive_fewer": sum(a < b for a, b in zip(adaptive, random, strict=True)),
        "adaptive_more": sum(a > b for a, b in zip(adaptive, random, strict=True)),
        "hardest": hardest,
        "by_seed": seeds,
    }


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(run(BINARY.resolve(), Path(tmp) / "request"), indent=2))
