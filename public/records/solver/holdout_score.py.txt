"""Score frozen holdout votes against exhaustive signed savings."""

import json
import subprocess
from collections import Counter
from fractions import Fraction
from pathlib import Path

from solver.abstain_score import replay, report, verify_old
from solver.disagreement_predict import disagreement
from solver.holdout_predict import DATA, SIZE

RESULTS = Path("solver/holdout-results.json")
RANK = ("holdout", "spread", "lowerMean")
CONTROLS = ("always", "positive", "local", "random")
METRICS = ("losses", "warnings", "avoided", "missed", "policy", *CONTROLS)


def risk(votes):
    if len(votes) != 4:
        raise ValueError("expected four holdout votes")
    return sum(x < 0 for x in votes)


def panel(cases, frozen):
    scores = Counter()
    losses, safe = Counter(), Counter()
    for i, (c, r) in enumerate(cases):
        if c["code"] != r["code"] or c["point"] not in c["top"]:
            raise ValueError("row mismatch")
        weight = Fraction(1, 1 if frozen else len(c["top"]))
        for j, v, far in zip(c["top"], c["votes"], c["far"], strict=True):
            if sum(v) != c["sum"]:
                raise ValueError("local sum drift")
            if frozen and j != c["point"]:
                continue
            g = r["gains"][j - 49]
            count, spread = risk(far), disagreement(v)
            warn = count >= 3
            bucket = losses if g < 0 else safe
            bucket[i, (count, spread, -c["sum"])] += weight
            scores["losses"] += weight * (g < 0)
            scores["warnings"] += weight * warn
            scores["avoided"] += weight * warn * max(0, -g)
            scores["missed"] += weight * warn * max(0, g)
            scores["policy"] += weight * g * (not warn)
            scores["always"] += weight * g
            scores["positive"] += weight * g * (c["sum"] > 0)
            scores["local"] += weight * g * (spread < 40)
    scores["random"] = scores["always"] * (1 - scores["warnings"] / len(cases))
    for (i, a), u in losses.items():
        for (j, b), v in safe.items():
            if i != j:
                scores["pairs"] += u * v
                for key, x, y in zip(RANK, a, b, strict=True):
                    scores[key] += u * v * Fraction((x > y) + (x >= y), 2)
    return scores


def summary(cs, rs):
    cases = list(zip(cs, rs, strict=True))
    if len(cases) != 2 * SIZE:
        raise ValueError("missing targets")
    for frozen in (False, True):
        a, b = [panel(rows, frozen) for rows in (cases[:SIZE], cases[SIZE:])]
        total = a.copy()
        total.update(b)
        print("Frozen" if frozen else "Tie average")
        print("panel", *RANK, "pairs", *METRICS)
        for name, t in (("A", a), ("B", b), ("pooled", total)):
            print(
                name,
                *[
                    round(float(t[k] / t["pairs"]), 5) if t["pairs"] else None
                    for k in RANK
                ],
                *[round(float(t[k]), 5) for k in ("pairs", *METRICS)],
            )
        print(
            "Ranking win",
            all(
                t["holdout"] > max(t["spread"], t["lowerMean"], t["pairs"] / 2)
                for t in (a, b)
            ),
        )
        print(
            "Policy win",
            all(t["policy"] > max(t[k] for k in CONTROLS) for t in (a, b)),
            flush=True,
        )


def evaluate():
    cs = json.loads(DATA.read_text())
    lines = subprocess.check_output(
        ["target/pair-layers"], input=" ".join(str(c["code"]) for c in cs), text=True
    ).splitlines()
    print("Index local_sum old_count selected_id signed_gain")
    rows = report(cs, lines)
    summary(cs, rows)
    return rows


if __name__ == "__main__":
    rows = evaluate()
    if rows != json.loads(RESULTS.read_text()):
        raise ValueError("holdout score drift")
    replay(rows)
    verify_old(rows)
