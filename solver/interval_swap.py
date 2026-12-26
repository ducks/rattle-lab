"""Post-hoc minimum repair of the first stress target's seven tests."""

import hashlib
import json
import subprocess
from pathlib import Path

from repair.proof import check
from solver import plateau as p
from solver.interval import counterexample

# Each of these seven rivals must be excluded even on 7x7. Their sets
# of distinguishing inputs are pairwise disjoint throughout 17x17.
PACK = (1163394, 33276, 1452501, 3295413, 33510, 1450305, 3295805)
ADDED = (1, -3)
REMOVED = (0, -2)


def model(pack, hits):
    def weights(code):
        return p.vector(v + 3 for v in p.decode(code))

    parts = [
        "from native.Bool use all_below",
        Path("solver/specs/Lib.antt").read_text(),
        f"""abbrev goalNet : List ℕ
goalNet = {weights(1745576)}""",
    ]
    for j, (code, (x, y)) in enumerate(zip(pack, hits, strict=True)):
        parts.append(f"""abbrev differs{j} : ℕ → ℕ → ℕ
differs{j} x y = cond (eqb (deep goalNet x y) (deep ({weights(code)}) x y)) 0 1
hit{j} : differs{j} {x + 8} {y + 8} ≡ 1
hit{j} = refl""")
    total = " + ".join(f"differs{j} x y" for j in range(7))
    parts.append(f"""result0 : all_below 17 (λ x. all_below 17 (λ y.
  leb ({total}) 1)) ≡ true
result0 = refl
uniquePoint : all_below 7 (λ x. all_below 7 (λ y.
  eqb (differs0 (x + 5) (y + 5)) (cond (eqb x 4 && eqb y 0) 1 0))) ≡ true
uniquePoint = refl""")
    return "\n".join(parts) + "\n"


def main():
    w = p.stress()[0]
    row = json.loads(p.STRESS.read_text())[0]
    ids = row[1]["tests"]
    new = p.GRID.index(ADDED)
    if (
        p.encode(w) != 1745576
        or len(set(ids)) != 7
        or len(ids) != 7
        or not all(0 <= i < 25 for i in ids)
    ):
        raise ValueError("stress case drift")
    labels = [p.evaluate(w, *point) for point in p.GRID]
    used = 0
    hits = []
    revised = (set(ids) - {p.GRID.index(REMOVED)}) | {new}
    for code in PACK:
        d = p.mask(labels, p.decode(code))
        if d & used or code not in row[2]["rivals"]:
            raise ValueError("bad packing")
        used |= d
        (hit,) = [i for i in revised if d >> i & 1]
        if hit >= 49:
            raise ValueError("witness outside 7x7")
        hits.append(p.GRID[hit])
        print("Rival", code, "differs at", p.GRID[hit], "support size", d.bit_count())
    if len(set(hits)) != 7:
        raise ValueError("not seven distinct tests")
    body = model(PACK, hits)
    check(body, header="")
    print(
        "AnTT and core checked seven hits, disjointness and sole 7x7 difference",
        hashlib.sha256(body.encode()).hexdigest(),
        flush=True,
    )
    # Duplicating the first rival preserves the hit but breaks disjointness.
    check(model(PACK[:1] + PACK[:-1], hits[:1] + hits[:-1]), header="", reject=True)
    print("Rejected duplicate rival")
    passed = []
    for removed in ids:
        trial = [new if i == removed else i for i in ids]
        request = " ".join(map(str, [p.encode(w), len(trial), *trial]))
        reply = subprocess.check_output(
            [p.SEARCH, "endpoint"], input=request, text=True
        ).strip()
        gap = counterexample(w, trial, reply)
        if gap is None:
            passed.append(p.GRID[removed])
        elif max(map(abs, gap["point"])) > 3:
            raise ValueError("failure does not refute this swap on 7x7")
        print(
            "Removed",
            p.GRID[removed],
            json.dumps(gap, sort_keys=True) if gap else "17x17 passed",
        )
    if passed != [REMOVED]:
        raise ValueError("swap result drift")


if __name__ == "__main__":
    main()
