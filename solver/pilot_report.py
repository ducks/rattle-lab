"""Validate recorded experiment inputs, transcripts and proof bindings offline."""

import json
import sys
from itertools import islice
from pathlib import Path

from solver.adaptive import GRID, validate_rows
from solver.certificate import claim
from solver.deep import trials
from solver.exhaustion import SOURCE, VERSION, digest, payload
from solver.pilot import SEED
from solver.questions import exclude_smaller

ARMS = ("planner", "previous", "random")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def grid(w):
    # Independent layer traversal to cross-check the scalar Python oracle.
    result = {}
    for point in GRID:
        pair = point
        for offset in (0, 6):
            pair = tuple(
                max(0, sum(a * b for a, b in zip(w[i : i + 3], (*pair, 1))))
                for i in (offset, offset + 3)
            )
        result[point] = sum(a * b for a, b in zip(w[12:], (*pair, 1)))
    return result


def passed(run, stage):
    return run.get(stage, {}).get("status") == "passed"


def validate(data):
    require(
        data["seed"] == SEED
        and data["protocol"] == digest(Path("docs/pilot-protocol.md").read_bytes()),
        "protocol mismatch",
    )
    require(
        data["source"] == digest(SOURCE.read_bytes())
        and data["verus"] == VERSION
        and data["proof"] == "verification results:: 43 verified, 0 errors",
        "checker mismatch",
    )
    items = {(r["case"], r["method"]): r for r in data["runs"]}
    expected = {(i, m) for i in range(10) for m in ARMS}
    expected.update(
        (i, "optimum")
        for i in range(10)
        if items.get((i, "planner"), {}).get("wrong_inputs") == 0
    )
    require(
        set(items) == expected and len(items) == len(data["runs"]),
        "missing or duplicate arm",
    )
    for i, (target, base, points) in enumerate(islice(trials(SEED), 10)):
        truth = grid(target)
        for m in (*ARMS, "optimum"):
            if (i, m) not in items:
                continue
            r = items[i, m]
            rows = r.get("rows", [])
            validate_rows(rows)
            require(all(truth[x, y] == z for x, y, z in rows), "wrong oracle answer")
            if m != "optimum":
                require(
                    r["base"] == base and r["target"] == target and len(rows) <= 32,
                    "wrong fixture",
                )
                if m == "random":
                    require(
                        [(x, y) for x, y, _ in rows] == points[: len(rows)],
                        "wrong order",
                    )
            if "patch" not in r:
                require(
                    r["status"] in ("timeout", "error", "budget", "inconsistent"),
                    "missing proposal",
                )
                require(
                    not any(s in r for s in ("rattle", "antt", "exhaustion")),
                    "evidence without proposal",
                )
                continue
            patch = r["patch"]
            actual = grid(patch)
            if m == "optimum":
                require(
                    actual == truth and r["status"] == "lower_checked",
                    "wrong optimum target",
                )
                exclude_smaller(
                    tuple(truth[p] for p in GRID), [], r["rivals"], len(rows)
                )
            else:
                require(
                    r["wrong_inputs"] == sum(actual[p] != truth[p] for p in GRID),
                    "wrong parity",
                )
                require(
                    sum(a != b for a, b in zip(base, patch)) <= 1
                    and r["status"] == ("keep" if patch == base else "repair"),
                    "illegal edit",
                )
                if passed(r, "rattle"):
                    require(r["rattle"]["value"] == patch, "wrong executable edit")
                if passed(r, "antt"):
                    require(
                        r["antt"]["value"] == digest(claim(base, rows, patch).encode()),
                        "wrong AnTT input",
                    )
            if passed(r, "exhaustion"):
                require(
                    r["exhaustion"]["value"] == digest(payload(patch, rows)),
                    "wrong checker input",
                )
    return items


def label(run):
    if "patch" not in run:
        return run["status"]
    if run.get("wrong_inputs", 0):
        return "wrong"
    if not passed(run, "exhaustion"):
        return "unchecked"
    if run["method"] == "optimum":
        return "minimum"
    if not passed(run, "antt"):
        return "unchecked"
    if run["status"] == "keep":
        return "keep"
    return "checked" if passed(run, "rattle") else "unchecked"


if __name__ == "__main__":
    runs = validate(json.loads(Path(sys.argv[1]).read_text()))
    for i in range(10):
        print(
            i,
            *(
                f"{m} {label(runs[i, m])} {len(runs[i, m].get('rows', []))}"
                for m in (*ARMS, "optimum")
                if (i, m) in runs
            ),
        )

    paired = [
        i for i in range(10) if all(label(runs[i, m]) == "checked" for m in ARMS[:2])
    ]
    for m in ARMS:
        cases = [runs[i, m] for i in range(10)]
        print(
            m,
            "checked repairs",
            sum(label(r) == "checked" for r in cases),
            "planning seconds",
            round(sum(r["wall"] for r in cases), 3),
        )
    print(
        "Jointly checked",
        len(paired),
        "planner vs previous calls",
        *[sum(len(runs[i, m]["rows"]) for i in paired) for m in ARMS[:2]],
    )
