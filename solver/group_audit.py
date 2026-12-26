"""Post-hoc diagnostics and a disjoint witness packing for panel A, row 10."""

import hashlib
import json
from pathlib import Path
from statistics import median

from repair.proof import check
from solver.group_predict import DATA, OLD, RULES, p
from solver.group_score import RESULTS, rates

PACK = (3596394, 8026527, 3596232, 8026365, 8083335, 8123085, 3409689, 1173531)


def model(c, r):
    j = c["group"]["point"]
    if (
        c["code"] != 4529973
        or p.GRID[j] != (-1, 8)
        or r["minimum"] != len(PACK)
        or r["code"] != c["code"]
    ):
        raise ValueError("unexpected target")
    (suite,) = [s for s in r["suites"] if s[0] == j]
    if len(suite) != 7:
        raise ValueError("wrong suite length")
    labels = [p.evaluate(p.decode(c["code"]), *xy) for xy in p.GRID]

    def weights(code):
        return p.vector(v + 3 for v in p.decode(code))

    parts = [
        "from native.Bool use all_below",
        Path("solver/specs/Lib.antt").read_text(),
        f"""abbrev targetNet : List ℕ
targetNet = {weights(c["code"])}
groupAnswer : deep targetNet 7 16 ≡ 1858
groupAnswer = refl""",
    ]
    used = 0
    for i, code in enumerate(PACK):
        d = p.mask(labels, p.decode(code))
        if not d & OLD or used & d & OLD:
            raise ValueError("invalid disjointness witness")
        used |= d
        (hit,) = (
            p.bits(d & OLD)
            if (d & OLD).bit_count() == 1
            else [n for n in suite[1:] if d >> n & 1]
        )
        x, y = p.GRID[hit]
        print(
            "Rival",
            code,
            "old hit",
            (x, y),
            "new answer",
            p.evaluate(p.decode(code), -1, 8),
        )
        parts.append(f"""abbrev net{i} : List ℕ
net{i} = {weights(code)}
abbrev diff{i} : ℕ → ℕ → ℕ
diff{i} x y = cond (eqb (deep targetNet x y) (deep net{i} x y)) 0 1
hit{i} : diff{i} {x + 8} {y + 8} ≡ 1
hit{i} = refl""")
    total = " + ".join(f"diff{i} x y" for i in range(len(PACK)))
    parts.append(f"""abbrev errors : ℕ → ℕ → ℕ
errors x y = {total}
separate : all_below 7 (λ x. all_below 7 (λ y. leb (errors (x + 5) (y + 5)) 1)) ≡ true
separate = refl
firstWrong : deep net0 7 16 ≡ 1856
firstWrong = refl
secondWrong : deep net1 7 16 ≡ 1857
secondWrong = refl
result0 : errors 7 16 ≡ 2
result0 = refl""")
    return "\n".join(parts) + "\n"


def diagnostics(cs, rs):
    for peak in sorted({c["group"]["peak"] for c in cs}):
        rows = [
            (c, r) for c, r in zip(cs, rs, strict=True) if c["group"]["peak"] == peak
        ]
        print(
            "Local gain",
            peak,
            "targets",
            len(rows),
            "possible",
            sum(bool(r["winning_ids"]) for _, r in rows),
            "median tied choices",
            median(len(c["group"]["top"]) for c, _ in rows),
        )
        print(
            "Expected",
            *[
                round(float(sum(col)), 4)
                for col in zip(*(rates(c, r) for c, r in rows))
            ],
        )
        print(
            "Frozen",
            *[
                sum(c[key]["point"] in r["winning_ids"] for c, r in rows)
                for key in RULES
            ],
        )


if __name__ == "__main__":
    cs = json.loads(DATA.read_text())
    rs = json.loads(RESULTS.read_text())
    diagnostics(cs, rs)
    body = model(cs[10], rs[10])
    check(body, header="")
    print(
        "AnTT and core checked eight hits, disjointness, answers and double hit",
        hashlib.sha256(body.encode()).hexdigest(),
    )
    check(body.replace("errors 7 16 ≡ 2", "errors 7 16 ≡ 3"), header="", reject=True)
    print("Rejected triple hit")
