"""Post-hoc lower bounds for one harmful and one helpful switch."""

import hashlib
import json

from repair.proof import check
from solver.abstain_audit import model
from solver.tiebreak_predict import DATA, p
from solver.tiebreak_score import RESULTS

TEN = (
    10788042,
    5901203,
    10788046,
    9610709,
    1077538,
    6017226,
    9610705,
    5901590,
    5901095,
    5901698,
)
# Row 77 needs a different packing for each tight lower bound.
CASES = (
    (11, 10196021, "point", (6, 2), 4, TEN),
    (11, 10196021, "pick", (8, -2), 1, TEN),
    (
        77,
        4132854,
        "point",
        (2, -4),
        1,
        (5955692, 4541094, 1120235, 1431909, 1116981, 6237572),
    ),
    (
        77,
        4132854,
        "pick",
        (7, -8),
        3,
        (5955692, 4541094, 1120235, 1431909, 1116981, 4482045),
    ),
)


def audit():
    cs = json.loads(DATA.read_text())
    rs = json.loads(RESULTS.read_text())
    for i, code, key, point, hits, rivals in CASES:
        c, r = cs[i], rs[i]
        j = c[key]
        (suite,) = [s for s in r["suites"] if s[0] == j]
        if (
            c["code"] != code
            or r["code"] != code
            or p.GRID[j] != point
            or len(r["old"]) != len(rivals)
            or len(suite) != 1 + len(rivals) - hits
            or r["gains"][j - 49] != hits - 1
        ):
            raise ValueError("switch witness drift")
        body = model(code, r["old"], point, hits, rivals)
        check(body, header="")
        print(
            i,
            key,
            point,
            "AnTT and core checked",
            len(rivals),
            "disjoint rivals, hits",
            hits,
            hashlib.sha256(body.encode()).hexdigest(),
        )
        bad = body.replace(f"≡ {hits}\nresult0", "≡ 0\nresult0")
        check(bad, header="", reject=True)
        print("Rejected zero hits at result0")


if __name__ == "__main__":
    audit()
