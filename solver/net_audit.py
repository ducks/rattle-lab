"""Post-hoc optimality check for panel B index 5 (global index 29)."""

import hashlib
import json
import subprocess
from pathlib import Path

from repair.proof import check
from solver.net_predict import DATA, choice, p
from solver.net_score import RESULTS

TARGET = 3653849
RIVALS = (
    6005105,
    6005099,
    1118757,
    1118595,
    1118262,
    1118100,
    1237443,
    1237437,
    9622886,
    1234283,
)


def model(old):
    def weights(code):
        return p.vector(v + 3 for v in p.decode(code))

    parts = [
        "from native.Bool use all_below",
        Path("solver/specs/Lib.antt").read_text(),
        f"""abbrev wanted : List ℕ
wanted = {weights(TARGET)}""",
    ]
    labels = [p.evaluate(p.decode(TARGET), *xy) for xy in p.GRID]
    for i, code in enumerate(RIVALS):
        w = p.decode(code)
        (j,) = [j for j in old if p.evaluate(w, *p.GRID[j]) != labels[j]]
        x, y = p.GRID[j]
        print(
            code,
            "old hit",
            (x, y),
            "answers",
            p.evaluate(w, -6, -8),
            p.evaluate(w, -8, -8),
        )
        parts.append(f"""abbrev diff{i} : ℕ → ℕ → ℕ
diff{i} x y = cond (eqb (deep wanted x y) (deep ({weights(code)}) x y)) 0 1
hit{i} : diff{i} {x + 8} {y + 8} ≡ 1
hit{i} = refl""")
    total = " + ".join(f"diff{i} x y" for i in range(len(RIVALS)))
    parts.append(f"""abbrev errors : ℕ → ℕ → ℕ
errors x y = {total}
separate : all_below 7 (λ x. all_below 7 (λ y. leb (errors (x + 5) (y + 5)) 1)) ≡ true
separate = refl
sampleHits : errors 2 0 ≡ 3
sampleHits = refl
switchHits : errors 0 0 ≡ 1
switchHits = refl
result0 : all_below 17 (λ x. all_below 17 (λ y. leb (errors x y) 3)) ≡ true
result0 = refl""")
    return "\n".join(parts) + "\n"


def audit():
    c = json.loads(DATA.read_text())[29]
    r = json.loads(RESULTS.read_text())[29]
    if (
        c["code"] != TARGET
        or r["code"] != TARGET
        or len(r["old"]) != len(RIVALS)
        or len(RIVALS) != 10
    ):
        raise ValueError("target drift")
    for key, point, cost in [("sample", (-6, -8), 8), ("switch", (-8, -8), 10)]:
        j = choice(c, key)["point"]
        (suite,) = [s for s in r["suites"] if s[0] == j]
        if p.GRID[j] != point or len(suite) != cost:
            raise ValueError("wrong choice or cost")
        print(key, [p.GRID[i] for i in suite])
    request = [TARGET]
    for side in p.SIDES:
        ids = r["old"] if side == 7 else range(side**2)
        request.extend([len(ids), *ids])
    out = subprocess.check_output(
        [p.SEARCH, "verify"], input=" ".join(map(str, request)), text=True
    )
    if out.strip() != f"{TARGET} ok":
        raise ValueError("old upper bound failed")
    print("Old suite replayed. Rival code, old hit, sample and switch answers")
    body = model(r["old"])
    check(body, header="")
    print(
        "AnTT and core checked ten hits, both counts, old and full bounds",
        hashlib.sha256(body.encode()).hexdigest(),
        flush=True,
    )
    bad = body.replace("leb (errors x y) 3", "leb (errors x y) 2")
    check(bad, header="", reject=True)
    print("Rejected upper bound of two")


if __name__ == "__main__":
    audit()
