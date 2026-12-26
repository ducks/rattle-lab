"""Audit hybrid traces, checker input digests and paired completion counts."""

import json
import sys
from collections import Counter
from itertools import islice
from pathlib import Path

from solver.adaptive import validate_base, validate_rows
from solver.certificate import claim
from solver.deep import trials
from solver.exhaustion import SOURCE, VERSION, digest, payload
from solver.hybrid import CAP
from solver.hybrid_trials import FRESH
from solver.pilot import SEED
from solver.pilot_report import grid, label, passed, require

METHODS = ("hybrid", "previous")
COMPLETE = {"checked", "keep"}


def validate(data, dev=False):
    expected = (
        {(i, "hybrid") for i in (4, 5, 6)}
        if dev
        else {(i, m) for i in range(100) for m in METHODS}
    )
    return validate_runs(data, SEED if dev else FRESH, expected)


def validate_runs(data, seed, expected):
    require(
        data["seed"] == seed
        and data["verus"] == VERSION
        and data["source"] == digest(SOURCE.read_bytes())
        and data["proof"] == "verification results:: 43 verified, 0 errors",
        "wrong evidence header",
    )
    cases = list(islice(trials(seed), max(i for i, _ in expected) + 1))
    runs = {(r["case"], r["method"]): r for r in data["runs"]}
    require(
        set(runs) == expected and len(runs) == len(data["runs"]),
        "incomplete or duplicate run",
    )
    for (i, m), r in runs.items():
        target, base, _ = cases[i]
        trace = r["rows"]
        validate_rows(trace)
        require(
            len(trace) <= CAP and target == r["target"] and base == r["base"],
            "wrong fixture",
        )
        truth = grid(target)
        require(all(truth[x, y] == z for x, y, z in trace), "wrong answer")
        if m in ("hybrid", "deletion") and "mode" in r["plan"]:
            require(
                r["plan"]["mode"] in ("fallback", "interrupted", "optimized")
                and 0 <= r["plan"]["opening"] <= len(trace),
                "bad handoff",
            )
        if r["status"] == "budget":
            require(len(trace) == CAP, "premature budget stop")
        if m in ("hybrid", "deletion") and "patch" in r:
            require("mode" in r["plan"], "missing handoff")
        if "patch" not in r:
            require(
                r["status"] in ("timeout", "budget", "error", "inconsistent"),
                "proposal missing",
            )
            require(
                not any(k in r for k in ("rattle", "antt", "exhaustion")),
                "proof without proposal",
            )
            continue
        patch = r["patch"]
        validate_base(patch)
        actual = grid(patch)
        require(
            r["wrong_inputs"] == sum(actual[p] != v for p, v in truth.items()),
            "wrong parity",
        )
        require(
            sum(a != b for a, b in zip(patch, base)) <= 1
            and r["status"] == ("keep" if patch == base else "repair"),
            "wrong edit",
        )
        for stage in ("antt", "exhaustion", *(["rattle"] if patch != base else [])):
            require(
                r[stage]["status"] in ("error", "timeout", "passed"),
                "missing verification",
            )
        if passed(r, "rattle"):
            require(r["rattle"]["value"] == patch, "Rattle mismatch")
        if passed(r, "antt"):
            require(
                r["antt"]["value"] == digest(claim(base, trace, patch).encode()),
                "AnTT mismatch",
            )
        if passed(r, "exhaustion"):
            require(
                r["exhaustion"]["value"] == digest(payload(patch, trace)),
                "checker mismatch",
            )
    return runs


def summarize(runs):
    for m in METHODS:
        items = [v for (_, method), v in runs.items() if method == m]
        print(
            m,
            dict(Counter(map(label, items))),
            "seconds",
            round(sum(v["wall"] for v in items), 2),
        )
        print(
            "All calls",
            sum(len(r["rows"]) for r in items),
            "wrong proposals",
            sum(r.get("wrong_inputs", 0) > 0 for r in items),
        )
        for stage in ("rattle", "antt", "exhaustion"):
            print(stage, dict(Counter(v[stage]["status"] for v in items if stage in v)))
    paired = [
        i for i in range(100) if all(label(runs[i, m]) in COMPLETE for m in METHODS)
    ]
    print("Both completed", len(paired))
    savings = Counter()
    for i in paired:
        delta = len(runs[i, "previous"]["rows"]) - len(runs[i, "hybrid"]["rows"])
        savings["fewer" if delta > 0 else "more" if delta < 0 else "tied"] += 1
    print("Hybrid queries", dict(savings))
    for mode in ("fallback", "interrupted", "optimized"):
        subset = [i for i in paired if runs[i, "hybrid"]["plan"].get("mode") == mode]
        print(
            mode,
            "completed pairs",
            len(subset),
            "saved calls",
            sum(
                len(runs[i, "previous"]["rows"]) - len(runs[i, "hybrid"]["rows"])
                for i in subset
            ),
        )
    for m in METHODS:
        print(
            m,
            "paired calls",
            sum(len(runs[i, m]["rows"]) for i in paired),
            "paired seconds",
            round(sum(runs[i, m]["wall"] for i in paired), 2),
        )
    print(
        "Hybrid paths",
        Counter(
            r.get("plan", {}).get("mode", "none")
            for (_, m), r in runs.items()
            if m == "hybrid"
        ),
    )


if __name__ == "__main__":
    summarize(validate(json.loads(Path(sys.argv[1]).read_text())))
