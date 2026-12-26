"""Concrete bounded rivals that differ at precisely one grid point."""

import hashlib
import json
from itertools import product
from pathlib import Path

from repair.proof import check
from solver.adaptive import outputs, validate_base
from solver.certificate import vector
from solver.pilot_report import grid

# Representatives under reflection and exchange of the two input axes.
# Each row describes h, g and the pulse ReLU applied to h and g.
SEEDS = {
    (8, 8): [-2, 3, -3, -3, 3, 1, 1, -1, -3],
    (8, 7): [-2, 3, -3, -3, 3, 2, 1, -2, -1],
    (8, 6): [-1, 2, -3, -2, 2, 3, 1, -3, 0],
    (7, 5): [-1, 2, -2, -2, 3, -1, 1, -2, 0],
    (8, 5): [-1, 2, -1, -2, 3, 1, 1, -1, 0],
    (7, 4): [-1, 2, 0, -2, 3, 2, 1, -2, 0],
    (8, 4): [-1, 3, -3, -2, 3, 3, 1, -2, 0],
    (7, 3): [-1, 3, -1, -1, 2, 1, 1, -3, 0],
    (8, 3): [-1, 3, 0, -1, 2, 2, 1, -2, 0],
    (7, 2): [-1, 3, 2, -1, 2, 3, 1, -3, 0],
    (8, 2): [0, 1, -1, -1, 3, 2, 1, -1, 0],
    (8, 0): [1, -3, -3, 0, -3, 1, 1, -2, -2],
    (8, 1): [1, -3, -3, 0, -3, 2, 1, -2, -1],
}


# Additional points can be isolated by h == 1 and g == 0.
EXTRA = {
    (6, 1): [1, -3, -2, 0, -3, 1],
    (6, 2): [-1, 3, 1, -1, 1, 3],
    (6, 3): [-1, 3, -2, -2, 2, 3],
    (6, 4): [-2, 3, 1, -2, 2, 3],
    (6, 5): [-2, 3, -2, -3, 3, 1],
    (7, 1): [1, -3, -3, 0, -3, 1],
    (7, 6): [-2, 3, -3, -3, 3, 1],
}


def witnesses(value):
    # One second-layer neuron is the constant 3. Set the output bias
    # to the residual after choosing a bounded integer gain.
    gain = max(-3, min(3, value // 3))
    found = {}
    seeds = {p: w + [0, 0, 3, 1, gain, value - 3 * gain] for p, w in SEEDS.items()}
    if abs(value) <= 3:
        # relu(2-h-2g) - relu(2-2h-2g) is 1 exactly at (1,0).
        seeds.update(
            {p: w + [-1, -2, 2, -2, -2, 2, 1, -1, value] for p, w in EXTRA.items()}
        )
    for (x, y), seed in seeds.items():
        for swap, s, t in product((False, True), (-1, 1), (-1, 1)):
            w = seed.copy()
            point = (x * s, y * t)
            for k in (0, 3):
                w[k] *= s
                w[k + 1] *= t
                if swap:
                    w[k], w[k + 1] = w[k + 1], w[k]
            if swap:
                point = point[::-1]
            validate_base(w)
            found[point] = w
    return found


def claim(value, items):
    lines = [
        "from native.Bool use all_below",
        Path("solver/specs/Lib.antt").read_text(),
        """abbrev spike : List ℕ → ℕ → ℕ → ℕ → Bool
spike w a b v = all_below 17 (λ x. all_below 17 (λ y.
  cond (eqb x a && eqb y b) (cond (eqb (deep w x y) v) false true) (eqb (deep w x y) v)))""",
    ]
    for j, ((x, y), w) in enumerate(items):
        lines.append(
            f"result{j} : spike ({vector(k + 3 for k in w)}) {x + 8} {y + 8} {value + 1857} ≡ true\nresult{j} = refl"
        )
    return "\n".join(lines) + "\n"


def audit(value, found):
    if len(found) != (152 if abs(value) <= 3 else 96):
        raise ValueError("missing distinct points")
    for point, w in found.items():
        validate_base(w)
        if [p for p, z in grid(w).items() if z != value] != [point]:
            raise ValueError("wrong support")


def constants():
    cases = {}
    for name in ("hybrid", "deletion"):
        evidence = json.loads(Path(f"solver/{name}.json").read_text())
        for r in evidence["runs"]:
            if r["method"] == "hybrid":
                values = set(outputs(r["target"]))
                if len(values) == 1:
                    cases.setdefault(values.pop(), []).append((name, r["case"]))
    return cases


def main():
    groups = constants()
    print("Constant targets by value", groups)
    for value, ids in sorted(groups.items()):
        found = witnesses(value)
        audit(value, found)
        body = claim(value, found.items())
        seconds = check(body, header="")
        print(
            value,
            len(ids),
            len(found),
            "AnTT and core passed",
            hashlib.sha256(body.encode()).hexdigest(),
            seconds,
            flush=True,
        )
    # Deliberately place the first disagreement at the wrong coordinate.
    w = witnesses(3)[8, 8]
    check(claim(3, [((8, 7), w)]), reject=True, header="")
    print("Rejected a displaced spike at (8,7)")


if __name__ == "__main__":
    main()
