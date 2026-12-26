"""Replay cap warnings using only the information available at each checkpoint."""

import argparse
import json
from collections import Counter
from pathlib import Path
from statistics import median

from solver.adaptive import GRID
from solver.difficulty import COUNT, SEED, opening, predict
from solver.hybrid_report import COMPLETE, label, require, validate_runs
from solver.pilot_report import grid

RULES = ("never", "constant", "majority", "primary", "opening")


def validate(data):
    records = validate_runs(data, SEED, {(i, "hybrid") for i in range(COUNT)})
    for r in records.values():
        values = Counter(grid(r["base"]).values())
        freq = max(values.values())
        expected = {
            "distinct": len(values),
            "modal": freq,
            "warn": len(values) <= 10 and freq >= 145,
        }
        require(r["before"] == expected, "changed pre-query forecast")
        it = iter(r["rows"])

        def replay(x, y, it=it):
            row = next(it, None)
            require(row is not None and row[:2] == [x, y], "opening query mismatch")
            return row[2]

        if "opening" in r["plan"]:
            forecast = opening(r["base"], replay)
            require(
                forecast == r["opening"]
                and len(forecast["prefix"]) == r["plan"]["opening"],
                "changed opening forecast",
            )
        else:
            require(r["status"] in ("budget", "error", "timeout"), "missing opening")
    return list(records.values())


def warnings(run):
    first = run["before"]
    return {
        "never": False,
        "constant": first["distinct"] == 1,
        "majority": first["modal"] > len(GRID) // 2,
        "primary": first["warn"],
        "opening": run["opening"]["prediction"]["warn"],
    }


def score(records, rule):
    counts = Counter()
    for r in records:
        actual = label(r)
        if actual not in COMPLETE and actual != "budget":
            counts["unknown"] += 1
            continue
        warned = warnings(r)[rule]
        if actual == "budget":
            counts["caught" if warned else "missed"] += 1
        else:
            counts["false_alarm" if warned else "clear"] += 1
    return counts


def paired_example():
    fixture = json.loads(Path("solver/hybrid.json").read_text())
    r = next(a for a in fixture["runs"] if a["case"] == 82 and a["method"] == "hybrid")
    other = r["base"].copy()
    other[7] = -2
    require(
        r["base"][7] == -3 and r["target"][7] == 2 and r["target"] == r["patch"],
        "wrong example",
    )
    require(sum(a != b for a, b in zip(r["base"], r["target"])) == 1, "wrong change")
    require(label(r) == "checked" and len(r["rows"]) == 14, "missing completed example")
    require(set(grid(other).values()) == {-1}, "second target changed")
    return other


def development():
    for file in ("hybrid", "deletion"):
        for r in json.loads(Path(f"solver/{file}.json").read_text())["runs"]:
            if r["method"] == "hybrid":
                r["before"] = predict(r["base"])
                answers = iter(r["rows"])

                def ask(x, y, source=answers):
                    a, b, z = next(source)
                    require((x, y) == (a, b), "development trace drift")
                    return z

                r["opening"] = opening(r["base"], ask)
                yield r


def rates(counts):
    def fraction(a, b):
        return round(a / (a + b), 4) if a + b else None

    return {
        "precision": fraction(counts["caught"], counts["false_alarm"]),
        "recall": fraction(counts["caught"], counts["missed"]),
        "risk_when_clear": fraction(counts["missed"], counts["clear"]),
    }


def summarize(records):
    print("outcomes", dict(Counter(map(label, records))))
    for rule in RULES:
        counts = score(records, rule)
        print(rule, dict(counts), rates(counts))
    for warn in (True, False):
        group = [
            r
            for r in records
            if r["before"]["warn"] == warn and label(r) in COMPLETE | {"budget"}
        ]
        checked = [r for r in group if label(r) in COMPLETE]
        print(
            "warn",
            warn,
            "n",
            len(group),
            "median calls spent",
            median(len(r["rows"]) for r in group) if group else None,
        )
        if checked:
            print(
                "median AnTT + exhaustion seconds on completions",
                round(
                    median(
                        r["antt"]["wall"] + r["exhaustion"]["wall"] for r in checked
                    ),
                    3,
                ),
            )
    lengths = [len(r["opening"]["prefix"]) for r in records]
    print("opening calls", min(lengths), median(lengths), max(lengths))
    for r in records:
        if label(r) in COMPLETE | {"budget"} and r["before"]["warn"] != (
            r["status"] == "budget"
        ):
            print(
                "miss" if r["status"] == "budget" else "false alarm",
                r["case"],
                r["before"],
                r["opening"]["prediction"],
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "report", type=Path, nargs="?", help="Stored evaluation to audit"
    )
    group.add_argument(
        "--forecast",
        type=Path,
        help="Only read base weights from a lab case instead of running the audit",
    )
    args = parser.parse_args()
    if args.forecast:
        data = json.loads(args.forecast.read_text())
        print(json.dumps(predict(data["base"])))
        return
    paired_example()
    print("Development")
    summarize(list(development()))
    print("Fresh")
    summarize(validate(json.loads(args.report.read_text())))


if __name__ == "__main__":
    main()
