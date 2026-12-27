"""Pair loss with safe choices on different targets and price each policy."""

import json
import subprocess
from collections import Counter
from fractions import Fraction
from pathlib import Path

from solver.abstain_score import replay, report, verify_old
from solver.disagreement_predict import DATA, disagreement

RESULTS = Path("solver/disagreement-results.json")


def panel(cases, frozen):
    scores = Counter()
    bins = []
    for c, r in cases:
        if c["code"] != r["code"] or c["point"] not in c["top"]:
            raise ValueError("row mismatch")
        weight = Fraction(1, 1 if frozen else len(c["top"]))
        risks = Counter()
        for j, v, warn in zip(c["top"], c["votes"], c["warn"], strict=True):
            risk = disagreement(v)
            if sum(v) != c["sum"] or warn != (risk >= 40):
                raise ValueError("decision drift")
            if frozen and j != c["point"]:
                continue
            g = r["gains"][j - 49]
            risks[(g < 0, risk, -c["sum"])] += weight
            scores["always"] += weight * g
            scores["losses"] += weight * (g < 0)
            scores["positive"] += weight * g * (c["sum"] > 0)
            scores["warn"] += weight * warn
            scores["avoid"] += weight * warn * max(0, -g)
            scores["miss"] += weight * warn * max(0, g)
            scores["policy"] += weight * g * (not warn)
        bins.append(risks)
    scores["random"] = scores["always"] * (1 - scores["warn"] / len(cases))
    for i, a in enumerate(bins):
        for j, b in enumerate(bins):
            if i == j:
                continue
            for (loss, x, m), u in a.items():
                if not loss:
                    continue
                for (bad, y, n), v in b.items():
                    if bad:
                        continue
                    scores["pairs"] += u * v
                    scores["risk"] += u * v * Fraction((x > y) + (x >= y), 2)
                    scores["mean"] += u * v * Fraction((m > n) + (m >= n), 2)
    return scores


def summary(cs, rs):
    cases = list(zip(cs, rs, strict=True))
    if len(cases) != 48:
        raise ValueError("missing targets")
    for frozen in (False, True):
        a, b = [panel(rows, frozen) for rows in (cases[:24], cases[24:])]
        total = a.copy()
        total.update(b)
        print("Frozen" if frozen else "Tie average")
        print(
            "panel disagreement lowerMean losses warnings avoided missed policy always positive random"
        )
        for name, t in (("A", a), ("B", b), ("pooled", total)):
            ranking = [
                round(float(t[key] / t["pairs"]), 5) if t["pairs"] else None
                for key in ("risk", "mean")
            ]
            print(
                name,
                *ranking,
                *[
                    round(float(t[k]), 5)
                    for k in (
                        "losses",
                        "warn",
                        "avoid",
                        "miss",
                        "policy",
                        "always",
                        "positive",
                        "random",
                    )
                ],
            )
        print(
            "Ranking win",
            all(t["risk"] > max(t["mean"], t["pairs"] / 2) for t in (a, b)),
        )
        print(
            "Policy win",
            all(
                t["policy"] > max(t["always"], t["positive"], t["random"])
                for t in (a, b)
            ),
            flush=True,
        )


def evaluate(cs):
    lines = subprocess.check_output(
        ["target/pair-layers"], input=" ".join(str(c["code"]) for c in cs), text=True
    ).splitlines()
    print("Index local_sum old_count selected_id signed_gain")
    rows = report(cs, lines)
    summary(cs, rows)
    return rows


if __name__ == "__main__":
    rows = evaluate(json.loads(DATA.read_text()))
    if rows != json.loads(RESULTS.read_text()):
        raise ValueError("score drift")
    replay(rows)
    verify_old(rows)
