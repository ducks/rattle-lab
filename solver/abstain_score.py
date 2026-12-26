"""Score a purchase and its counterfactual on the very same point."""

import json
import subprocess
from fractions import Fraction
from pathlib import Path

from solver.abstain_predict import DATA, THRESHOLDS, decisions, p
from solver.net_score import OUT, curve, replay, savings, unpack

RESULTS = Path("solver/abstain-results.json")


def report(choices, lines):
    rows = []
    for i, (c, line) in enumerate(zip(choices, lines, strict=True)):
        ds = [unpack(x) for x in json.loads(line)[0]]
        old, suites = curve(ds)
        gains = [len(old) - len(s) for s in suites]
        if savings(ds) != (
            len(old),
            [j for j, g in zip(OUT, gains, strict=True) if g > 0],
        ):
            raise ValueError("binary oracle disagreement")
        j = c["point"]
        print(i, c["sum"], len(old), j, gains[j - 49], flush=True)
        rows.append(
            {"code": c["code"], "old": old, "gains": gains, "suites": [suites[j - 49]]}
        )
    return rows


def metrics(cases, rule, frozen):
    bought = avoided = missed = losses = possible = 0
    for c, r in cases:
        if (
            c["code"] != r["code"]
            or decisions(c["sum"]) != c["buy"]
            or c["point"] not in c["top"]
        ):
            raise ValueError("bad decision")
        ids = [c["point"]] if frozen else c["top"]
        gains = [r["gains"][j - 49] for j in ids]
        plus = Fraction(sum(max(g, 0) for g in gains), len(ids))
        minus = Fraction(sum(max(-g, 0) for g in gains), len(ids))
        possible += plus
        if c["buy"][rule]:
            bought += 1
            losses += minus
        else:
            avoided += minus
            missed += plus
    always = possible - losses - avoided
    return (
        bought,
        possible - missed - losses,
        always,
        always * bought / len(cases),
        avoided,
        losses,
        missed,
        possible,
    )


def summary(choices, rows):
    cases = list(zip(choices, rows, strict=True))
    if len(cases) != 48:
        raise ValueError("incomplete panels")
    print("panel rule buys net always matched avoided retainedLoss missed ceiling")
    for frozen in (False, True):
        print("Frozen" if frozen else "Tie average")
        for rule in THRESHOLDS:
            a, b = [metrics(part, rule, frozen) for part in (cases[:24], cases[24:])]
            for name, v in (
                ("A", a),
                ("B", b),
                ("Total", [x + y for x, y in zip(a, b, strict=True)]),
            ):
                print(name, rule, v[0], *[round(float(x), 5) for x in v[1:]])
            if not frozen and rule == "positive":
                print(
                    "Consistent improvement",
                    all(v[1] > max(0, v[2], v[3]) for v in (a, b)),
                    flush=True,
                )


def verify_old(rows):
    requests = []
    for r in rows:
        request = [r["code"]]
        for side in p.SIDES:
            ids = r["old"] if side == 7 else range(side**2)
            request.extend([len(ids), *ids])
        requests.append(" ".join(map(str, request)))
    out = subprocess.check_output(
        [p.SEARCH, "verify"], input="\n".join(requests), text=True
    )
    if out.splitlines() != [str(r["code"]) + " ok" for r in rows]:
        raise ValueError("old suite replay failed")
    print(len(rows), "old suites checked against all vectors")


if __name__ == "__main__":
    choices = json.loads(DATA.read_text())
    lines = subprocess.check_output(
        ["target/pair-layers"],
        input=" ".join(str(c["code"]) for c in choices),
        text=True,
    ).splitlines()
    print("index local_sum old_count selected_id signed_gain")
    rows = report(choices, lines)
    if rows != json.loads(RESULTS.read_text()):
        raise ValueError("result drift")
    summary(choices, rows)
    replay(rows)
    verify_old(rows)
