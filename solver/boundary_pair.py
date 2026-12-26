"""Post-hoc witness for fresh 22. Two old questions become one."""

import hashlib
import json
from pathlib import Path

from repair.proof import check
from solver import plateau as p

CODES = (8981112, 11020611, 5903274)
OLD = [(0, 0), (-3, -3), (0, -1), (1, 2), (2, -3)]
NEW = (-4, -5)


def model():
    parts = [
        "from native.Bool use all_below",
        Path("solver/specs/Lib.antt").read_text(),
    ]
    for i, c in enumerate(CODES):
        weights = p.vector(v + 3 for v in p.decode(c))
        parts.append(f"abbrev net{i} : List ℕ\nnet{i} = {weights}")
    parts.append("""abbrev separate : ℕ → ℕ → Bool
separate x y = leb ((cond (eqb (deep net0 x y) (deep net1 x y)) 0 1) +
  (cond (eqb (deep net0 x y) (deep net2 x y)) 0 1)) 1
result0 : all_below 7 (λ x. all_below 7 (λ y. separate (x + 5) (y + 5))) ≡ true
result0 = refl""")
    for j, (x, y) in enumerate([*OLD, NEW]):
        values = [p.evaluate(p.decode(c), x, y) for c in CODES]
        print((x, y), values)
        for i, value in enumerate(values):
            parts.append(
                f"answer{j}{i} : deep net{i} {x + 8} {y + 8} ≡ {value + 1857}\nanswer{j}{i} = refl"
            )
    return "\n".join(parts) + "\n"


if __name__ == "__main__":

    def chosen(path):
        return next(
            r
            for r in json.loads(Path(path).read_text())
            if r["batch"] == "fresh" and r["index"] == 22
        )

    row = chosen("solver/boundary.json")
    if (
        chosen("solver/minimum-change.json")["target"] != CODES[0]
        or row["side"] != 7
        or [p.GRID[i] for i in row["start"]] != sorted(OLD, key=p.GRID.index)
        or {p.GRID[i] for i in row["finish"]} != set(OLD[2:] + [NEW])
    ):
        raise ValueError("pair no longer matches fresh 22")
    body = model()
    check(body, header="")
    print(
        "AnTT and core checked disjoint errors and six triples",
        hashlib.sha256(body.encode()).hexdigest(),
    )
    bad = body.replace("all_below 7", "all_below 11").replace(
        "x + 5) (y + 5)", "x + 3) (y + 3)"
    )
    check(bad, header="", reject=True)
    print("Rejected disjointness on 11x11")
