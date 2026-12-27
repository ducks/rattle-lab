"""Post-hoc checks for two expanded ties with opposite effects."""

import hashlib
import json

from repair.proof import check
from solver.abstain_audit import model
from solver.blend_predict import DATA, p
from solver.blend_score import RESULTS

CASES = (
    (
        115,
        8419830,
        (
            5901306,
            5900811,
            9617376,
            5900919,
            5901414,
            6020737,
            9617380,
            6017573,
            6020733,
            1077889,
        ),
        ((5, 7), 3),
        ((-6, -7), 2),
    ),
    (125, 176819, (163940, 174299), ((5, -8), 0), ((7, -4), 1)),
)


def audit():
    cs = json.loads(DATA.read_text())
    rs = json.loads(RESULTS.read_text())
    for i, code, rivals, baseline, blend in CASES:
        c, r = cs[i], rs[i]
        a, b = c["point"] - 49, c["pick"] - 49
        if (
            c["code"] != code
            or r["code"] != code
            or len(r["old"]) != len(rivals)
            or c["local"][a] - c["local"][b] != 1
            or c["far"][b] - c["far"][a] != 1
            or not set(c["top"]) < set(c["tied"])
        ):
            raise ValueError("expanded tie drift")
        for key, (point, hits) in (("point", baseline), ("pick", blend)):
            j = c[key]
            (suite,) = [s for s in r["suites"] if s[0] == j]
            if (
                p.GRID[j] != point
                or len(suite) != 1 + len(rivals) - hits
                or r["gains"][j - 49] != hits - 1
            ):
                raise ValueError("blend suite drift")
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
            bad = body.replace(f"≡ {hits}\nresult0", f"≡ {hits + 1}\nresult0")
            check(bad, header="", reject=True)
            print("Rejected one extra hit at result0")


if __name__ == "__main__":
    audit()
