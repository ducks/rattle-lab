"""Post-hoc witnesses for switches away from and into a net loss."""

import hashlib
import json

from repair.proof import check
from solver.abstain_audit import model
from solver.replication_predict import DATA, p
from solver.replication_score import RESULTS

CASES = (
    (
        22,
        8647799,
        (
            4483364,
            4483526,
            1298493,
            1298499,
            1120611,
            4308528,
            11007324,
            1119317,
            4540442,
            4540280,
        ),
        ((-6, 4), 2),
        ((7, -4), 0),
    ),
    (
        107,
        9225253,
        (5899564, 1077695, 5898384, 6234560, 9618647, 5893523, 5893532),
        ((5, -1), 0),
        ((8, -5), 3),
    ),
)


def audit():
    cs = json.loads(DATA.read_text())
    rs = json.loads(RESULTS.read_text())
    for i, code, rivals, local, refined in CASES:
        c, r = cs[i], rs[i]
        if (
            c["code"] != code
            or r["code"] != code
            or c["sum"] != 0
            or len(r["old"]) != len(rivals)
        ):
            raise ValueError("replication witness drift")
        for key, (point, hits) in (("point", local), ("pick", refined)):
            j = c[key]
            (suite,) = [s for s in r["suites"] if s[0] == j]
            if (
                p.GRID[j] != point
                or len(suite) != 1 + len(rivals) - hits
                or r["gains"][j - 49] != hits - 1
            ):
                raise ValueError("replication suite drift")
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
            bad = body.replace(f"≡ {hits}\nresult0", "≡ 1\nresult0")
            check(bad, header="", reject=True)
            print("Rejected one hit at result0")


if __name__ == "__main__":
    audit()
