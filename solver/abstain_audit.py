"""Two post-hoc lower bounds for opposite outcomes at the same threshold."""

import hashlib
import json
from pathlib import Path

from repair.proof import check
from solver.abstain_score import DATA, RESULTS, p

# Index, target, chosen input, number of the ten rivals caught there, rivals.
CASES = [
    (
        25,
        14241706,
        (2, 4),
        0,
        (
            14049358,
            14049304,
            10864487,
            10864485,
            10685419,
            10685365,
            9405790,
            9405736,
            13874518,
            9407788,
        ),
    ),
    (
        26,
        11193817,
        (-7, 6),
        2,
        (
            5893668,
            5893614,
            1119690,
            1119636,
            9619158,
            9619156,
            9618429,
            9618427,
            9616833,
            1237329,
        ),
    ),
]


def model(code, old, point, hits, rivals):
    def weights(c):
        return p.vector(v + 3 for v in p.decode(c))

    labels = [p.evaluate(p.decode(code), *xy) for xy in p.GRID]
    parts = [
        "from native.Bool use all_below",
        Path("solver/specs/Lib.antt").read_text(),
        f"""abbrev wanted : List ℕ
wanted = {weights(code)}""",
    ]
    for i, c in enumerate(rivals):
        w = p.decode(c)
        (j,) = [j for j in old if p.evaluate(w, *p.GRID[j]) != labels[j]]
        x, y = p.GRID[j]
        parts.append(f"""abbrev diff{i} : ℕ → ℕ → ℕ
diff{i} x y = cond (eqb (deep wanted x y) (deep ({weights(c)}) x y)) 0 1
hit{i} : diff{i} {x + 8} {y + 8} ≡ 1
hit{i} = refl""")
    total = " + ".join(f"diff{i} x y" for i in range(len(rivals)))
    a, b = point
    parts.append(f"""abbrev errors : ℕ → ℕ → ℕ
errors x y = {total}
separate : all_below 7 (λ x. all_below 7 (λ y. leb (errors (x + 5) (y + 5)) 1)) ≡ true
separate = refl
result0 : errors {a + 8} {b + 8} ≡ {hits}
result0 = refl""")
    return "\n".join(parts) + "\n"


def audit():
    cs = json.loads(DATA.read_text())
    rs = json.loads(RESULTS.read_text())
    for i, code, point, hits, rivals in CASES:
        c, r = cs[i], rs[i]
        j = c["point"]
        (suite,) = r["suites"]
        if (
            c["code"] != code
            or r["code"] != code
            or c["sum"] != 0
            or c["buy"]["positive"]
            or p.GRID[j] != point
            or suite[0] != j
            or len(r["old"]) != 10
            or len(rivals) != 10
            or len(suite) != 11 - hits
            or r["gains"][j - 49] != hits - 1
        ):
            raise ValueError("threshold case drift")
        body = model(code, r["old"], point, hits, rivals)
        check(body, header="")
        print(
            i,
            code,
            point,
            "AnTT and core checked ten disjoint rivals and outside hit count",
            hits,
            hashlib.sha256(body.encode()).hexdigest(),
            flush=True,
        )
        bad = body.replace(f"≡ {hits}\nresult0", "≡ 1\nresult0")
        check(bad, header="", reject=True)
        print("Rejected one hit", flush=True)


if __name__ == "__main__":
    audit()
