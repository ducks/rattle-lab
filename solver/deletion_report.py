"""Summarize the timed comparison, separating runs that reached exact cover."""

import json
import sys
from collections import Counter
from pathlib import Path

from solver.deletion import ARMS, SEED, N
from solver.hybrid_report import COMPLETE, label, require, validate_runs


def validate(data):
    runs = validate_runs(data, SEED, {(i, m) for i in range(N) for m in ARMS})
    for (i, m), r in runs.items():
        phase = r["cover"]["phase"]
        require(
            phase == "not_reached"
            or (
                phase == "skipped"
                if m == "deletion"
                else phase in ("entered", "returned")
            ),
            "wrong cover phase",
        )
        if phase == "skipped":
            require(r["plan"]["mode"] == "interrupted", "missing control interruption")
        if phase == "returned":
            require(r["plan"]["mode"] == "optimized", "missing optimizer result")
    return runs


def summarize(runs):
    for m in ARMS:
        entries = [runs[i, m] for i in range(N)]
        print(
            m,
            Counter(label(r) for r in entries),
            Counter(r["cover"]["phase"] for r in entries),
        )
        print(
            "all planning CPU",
            round(sum(r["cpu"] for r in entries), 3),
            "wall",
            round(sum(r["wall"] for r in entries), 3),
        )
    pairs = [i for i in range(N) if all(label(runs[i, m]) in COMPLETE for m in ARMS)]
    shared = [
        i
        for i in pairs
        if all(runs[i, m]["cover"]["phase"] != "not_reached" for m in ARMS)
    ]
    for name, subset in (
        ("paired", pairs),
        ("both reached cover", shared),
        (
            "optimizer returned",
            [i for i in shared if runs[i, "hybrid"]["cover"]["phase"] == "returned"],
        ),
    ):
        print(name, len(subset))
        for m in ARMS:
            print(
                m,
                sum(len(runs[i, m]["rows"]) for i in subset),
                "calls",
                round(sum(runs[i, m]["cpu"] for i in subset), 3),
                "CPU seconds",
            )
        print(
            "calls saved by hybrid",
            {
                i: d
                for i in subset
                if (
                    d := len(runs[i, "deletion"]["rows"])
                    - len(runs[i, "hybrid"]["rows"])
                )
            },
        )


if __name__ == "__main__":
    summarize(validate(json.loads(Path(sys.argv[1]).read_text())))
