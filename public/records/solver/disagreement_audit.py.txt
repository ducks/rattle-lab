"""Post-hoc checks of two unanimous votes and a costly false alarm."""

import hashlib
import json
from fractions import Fraction

from repair.proof import check
from solver.abstain_audit import model
from solver.disagreement_predict import DATA, disagreement, p
from solver.disagreement_score import RESULTS, panel

# Index, target, point, expected old question count, rivals, outside hits.
# The second pack for row 40 certifies the residual lower bound.
CASES = [
    (
        0,
        5937187,
        (-8, 4),
        10,
        (
            9266389,
            9266335,
            6081518,
            6081516,
            5902450,
            5902396,
            4622821,
            4622767,
            9091549,
            4624819,
        ),
        3,
    ),
    (
        11,
        12426340,
        (-3, -8),
        7,
        (11017612, 11017558, 6217633, 6217579, 5902489, 4644667, 13927329),
        0,
    ),
    (
        40,
        1126100,
        (-4, -8),
        10,
        (
            6224281,
            6224277,
            1108384,
            1108380,
            1107653,
            1107649,
            1064783,
            1064675,
            1108676,
            1068887,
        ),
        5,
    ),
    (
        40,
        1126100,
        (-4, -8),
        10,
        (6224281, 1108384, 1107653, 1064783, 1344574, 1068887),
        0,
    ),
]


def ranking_check(cases):
    # Independent calculation using all points, not grouped vote counts.
    losses = []
    safe = []
    for i, (c, r) in enumerate(cases):
        for j, v in zip(c["top"], c["votes"], strict=True):
            signs = [(x > 0) - (x < 0) for x in v]
            d = sum(x != y for t, x in enumerate(signs) for y in signs[:t])
            dest = losses if r["gains"][j - 49] < 0 else safe
            dest.append((i, d, -sum(v), len(c["top"])))
    score = panel(cases, False)
    total = rank = mean = Fraction()
    for i, x, m, n in losses:
        for j, y, z, k in safe:
            if i == j:
                continue
            total += Fraction(1, n * k)
            rank += Fraction(2 if x > y else int(x == y), 2 * n * k)
            mean += Fraction(2 if m > z else int(m == z), 2 * n * k)
    if (total, rank, mean) != (score["pairs"], score["risk"], score["mean"]):
        raise ValueError("ranking mismatch")
    print("Pointwise ranking matched", float(total), "weighted pairs", flush=True)


def audit():
    cs = json.loads(DATA.read_text())
    rs = json.loads(RESULTS.read_text())
    cases = list(zip(cs, rs, strict=True))
    ranking_check(cases[:24])
    ranking_check(cases[24:])
    for i, code, point, k, rivals, hits in CASES:
        c, r = cases[i]
        j = c["point"]
        v = c["votes"][c["top"].index(j)]
        (suite,) = r["suites"]
        if (
            c["code"] != code
            or p.GRID[j] != point
            or k != len(r["old"])
            or suite[0] != j
            or (i in (0, 11) and any(v))
            or (i == 40 and disagreement(v) != 65)
            or len(suite) != {0: 8, 11: 8, 40: 7}[i]
        ):
            raise ValueError("case drift")
        questions = r["old"] if len(rivals) == k else suite[1:]
        body = model(code, questions, point, hits, rivals)
        check(body, header="")
        print(
            i,
            code,
            point,
            "votes",
            v,
            "AnTT and core checked",
            len(rivals),
            "disjoint rivals, hits",
            hits,
            hashlib.sha256(body.encode()).hexdigest(),
            flush=True,
        )
        bad = body.replace(f"≡ {hits}\nresult0", "≡ 1\nresult0")
        check(bad, header="", reject=True)
        print("Rejected one hit", flush=True)


if __name__ == "__main__":
    audit()
