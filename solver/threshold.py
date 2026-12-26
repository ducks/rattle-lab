"""Independent finite reproduction of Zamaraeva, Example 5 (arXiv 1502.04340)."""

import hashlib
import json
from fractions import Fraction
from itertools import combinations_with_replacement, product
from pathlib import Path

from repair.proof import check
from solver.certificate import vector

GRID = tuple(product(range(4), repeat=2))
FULL = (1 << len(GRID)) - 1
TARGET = {(1, 2), (1, 3), (2, 2), (2, 3)}
DATA = Path("solver/threshold.json")


def mask(points):
    return sum(1 << GRID.index(p) for p in set(points))


def points(bits):
    return [list(p) for i, p in enumerate(GRID) if bits >> i & 1]


def feasible(bits):
    """Normalize a to -1, 0 or 1 and solve strict bounds on b exactly."""
    inside = [p for i, p in enumerate(GRID) if bits >> i & 1]
    outside = [p for i, p in enumerate(GRID) if not bits >> i & 1]
    for a in (-1, 0, 1):
        lo = hi = None
        for (x, y), (u, v) in product(inside, outside):
            # Need a*x + b*y < a*u + b*v.
            if y == v:
                if a * (u - x) <= 0:
                    break
                continue
            bound = Fraction(a * (u - x), y - v)
            if y > v:
                if hi is None or bound < hi:
                    hi = bound
            elif lo is None or bound > lo:
                lo = bound
            if lo is not None and hi is not None and lo >= hi:
                break
        else:
            return True
    return False


def inequalities():
    """Find small integer witnesses. Completeness is checked separately."""
    result = {}
    for a, b in sorted(product(range(-6, 7), repeat=2), key=lambda t: sum(map(abs, t))):
        scores = [a * x + b * y for x, y in GRID]
        for c in sorted({min(scores) - 1, *scores}):
            result.setdefault(
                sum(1 << i for i, z in enumerate(scores) if z <= c), [a, b, c]
            )
    return result


def minimal_sets(target, behaviors):
    """Mark every subset of an agreement set as insufficient."""
    bad = bytearray(FULL + 1)
    for rival in behaviors:
        if rival != target:
            bad[FULL ^ (target ^ rival)] = 1
    for m in range(FULL, -1, -1):
        if bad[m]:
            rest = m
            while rest:
                bit = rest & -rest
                bad[m ^ bit] = 1
                rest -= bit
    return [
        m
        for m in range(FULL + 1)
        if not bad[m] and all(bad[m ^ (1 << i)] for i in range(16) if m >> i & 1)
    ]


def reproduce():
    half = inequalities()
    exact = {m for m in range(FULL + 1) if feasible(m)}
    if exact != half.keys():
        raise ValueError("half-plane enumerations disagree")
    pairs = {}
    for a, b in combinations_with_replacement(sorted(exact), 2):
        pairs.setdefault(a & b, [a, b])
    f = mask(TARGET)
    if f not in pairs:
        raise ValueError("target absent")
    essential = sum(1 << i for i in range(16) if f ^ (1 << i) in pairs)
    survivors = [m for m in pairs if m != f and not (m ^ f) & essential]
    minimal = minimal_sets(f, pairs)
    if set.intersection(*(set(map(tuple, points(m))) for m in minimal)) != set(
        map(tuple, points(essential))
    ):
        raise ValueError("singleton and teaching set calculations disagree")
    evidence = {
        "half_planes": len(exact),
        "behaviors": len(pairs),
        "target": points(f),
        "essential": points(essential),
        "minimal": [points(m) for m in minimal],
        "survivors": [points(m) for m in survivors],
        "examples": [
            {"positive": points(m), "inequalities": [half[t] for t in pairs[m]]}
            for m in [
                f,
                *survivors,
                *[f ^ (1 << i) for i in range(16) if essential >> i & 1],
            ]
        ],
    }
    return evidence, sorted(exact), pairs


def claim(half, pairs, negative=False):
    """Check both suites on the Cartesian square of the supplied half-plane masks."""
    f = mask(TARGET)
    core = {(0, 3), (1, 1), (1, 2), (2, 1), (2, 2), (3, 3)}
    g = mask({(1, 2), (2, 2)})
    lines = [
        """from Prim.Native.Nat use ℕ, ◌*◌, ◌/◌, ◌%◌
from native.Bool use eqb, all_below
from std.Bool use Bool, true, false, cond, ◌&&◌
from std.List use List, [], ◌∷◌
from native.List use get_or
from std.Path use refl, ◌≡◌

abbrev cuts : List ℕ""",
        "cuts = " + vector(half),
        "abbrev powers : List ℕ",
        "powers = " + vector(1 << i for i in range(16)),
        """abbrev bit : ℕ → ℕ → ℕ
bit m i = (m / get_or powers i 1) % 2

abbrev value : ℕ → ℕ → ℕ → ℕ
value a b i = bit a i * bit b i

abbrev realizes : ℕ → ℕ → ℕ → Bool
realizes a b t = all_below 16 (λ i. eqb (value a b i) (bit t i))

abbrev accepts : ℕ → ℕ → Bool""",
    ]
    lines.append(
        "accepts a b = "
        + " && ".join(
            f"eqb (value a b {GRID.index(p)}) {int(p in TARGET)}" for p in sorted(core)
        )
    )
    conclusion = f"realizes a b {f}"
    if not negative:
        conclusion = (
            f"cond (eqb (value a b 7) 0 && eqb (value a b 11) 0) true ({conclusion})"
        )
    lines.extend(
        [
            "abbrev sufficient : ℕ → ℕ → Bool",
            f"sufficient a b = cond (accepts a b) ({conclusion}) true",
            f"result0 : all_below {len(half)} (λ i. all_below {len(half)} (λ j. sufficient (get_or cuts i 0) (get_or cuts j 0))) ≡ true",
            "result0 = refl",
        ]
    )
    for k, m in enumerate([f, g, *[f ^ (1 << GRID.index(p)) for p in sorted(core)]], 1):
        a, b = pairs[m]
        lines.extend(
            [
                f"result{k} : realizes (get_or cuts {half.index(a)} 0) (get_or cuts {half.index(b)} 0) {m} ≡ true",
                f"result{k} = refl",
            ]
        )
    return "\n".join(lines) + "\n"


def main():
    evidence, half, pairs = reproduce()
    if evidence != json.loads(DATA.read_text()):
        raise ValueError("threshold evidence drift")
    print(
        len(half),
        "half-planes,",
        len(pairs),
        "intersections,",
        len(evidence["survivors"]),
        "rivals after six tests",
        flush=True,
    )
    body = claim(half, pairs)
    check(body, header="")
    print("AnTT and core passed", hashlib.sha256(body.encode()).hexdigest(), flush=True)
    check(claim(half, pairs, True), header="", reject=True)
    print("Rejected sufficiency of six tests")


if __name__ == "__main__":
    main()
