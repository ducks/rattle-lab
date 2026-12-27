"""Post-hoc counting witness for a loss despite twenty zero votes."""

import hashlib
import json

from repair.proof import check
from solver.abstain_audit import model
from solver.holdout_predict import DATA, p
from solver.holdout_score import RESULTS

RIVALS = (1121671, 4487270, 6238826, 6239008, 9144494, 9206342, 9206524)


def audit():
    choices = json.loads(DATA.read_text())
    results = json.loads(RESULTS.read_text())
    tied = sum(
        max(r["gains"][j - 49] for j in c["top"])
        for c, r in zip(choices, results, strict=True)
    )
    print(
        "Best among local ties",
        tied,
        "all points",
        sum(max(r["gains"]) for r in results),
    )
    c, r = choices[81], results[81]
    point = c["point"]
    j = c["top"].index(point)
    (suite,) = r["suites"]
    if (
        c["code"] != 9370306
        or r["code"] != c["code"]
        or p.GRID[point] != (6, 4)
        or c["votes"][j] != [0] * 16
        or c["far"][j] != [0] * 4
        or len(r["old"]) != 4
        or len(suite) != 5
        or suite[0] != point
        or r["gains"][point - 49] != -1
    ):
        raise ValueError("unanimous loss case drift")
    # The inherited model checks one old hit per rival. Here any old
    # point may catch up to two rivals, so three tests cover at most six.
    body = model(c["code"], r["old"], (6, 4), 0, RIVALS)
    bound = "leb (errors (x + 5) (y + 5)) 1"
    if body.count(bound) != 1:
        raise ValueError("old hit bound missing")
    body = body.replace(bound, "leb (errors (x + 5) (y + 5)) 2")
    check(body, header="")
    print(
        "81 AnTT and core checked seven rivals, at most two per old point, zero at (6, 4)",
        hashlib.sha256(body.encode()).hexdigest(),
    )
    bad = body.replace("≡ 0\nresult0", "≡ 1\nresult0")
    check(bad, header="", reject=True)
    print("Rejected one outside hit at result0")


if __name__ == "__main__":
    audit()
