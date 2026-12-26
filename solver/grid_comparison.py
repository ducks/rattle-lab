"""Matched targets under real half-plane intersections and bounded integer ReLU rivals."""

import argparse
import io
import json
import subprocess
import tempfile
import zipfile
from fractions import Fraction
from functools import lru_cache
from itertools import combinations_with_replacement, pairwise, product
from pathlib import Path

from repair.proof import check
from solver import exhaustion
from solver.adaptive import validate_base
from solver.certificate import vector
from solver.deep import evaluate
from solver.questions import cover

DATA = Path("solver/grid-comparison.json")
SIDES = range(3, 7)
KINDS = ("block", "diagonal")


def offsets(n, kind=None):
    if kind == "wide":
        if n != 10:
            raise ValueError("wide requires ten rows")
        return 8, 8
    if kind == "center":
        return n // 2, n // 2
    return (n - 2) // 2, n - 2


def case(n, kind):
    x, y = offsets(n, kind)
    columns = 17 if kind == "wide" else n
    grid = [(i - x, j - y) for i, j in product(range(columns), range(n))]
    if kind in ("block", "wide"):
        labels = [int(a in (0, 1) and b >= 0) for a, b in grid]
        nodes = [3, -2, -3, -3, -2, 0]
    elif kind in ("diagonal", "center"):
        labels = [int(a + x == b + y) for a, b in grid]
        nodes = [1, -1, x - y, -1, 1, y - x]
    else:
        raise ValueError(kind)
    w = nodes + [-1, -1, 1, 0, 0, 0, 1, 0, 0]
    validate_base(w)
    if labels != [evaluate(w, *p) for p in grid]:
        raise ValueError("target mismatch")
    return grid, labels, w


def source(n, verified, kind=None):
    """Specialize only the point count and coordinate map of the frozen searches."""
    x, y = offsets(n, kind)
    path = exhaustion.SOURCE if verified else Path("solver/structure.rs")
    src = path.read_text()
    if verified:
        src = src.replace("i / 17 - 8, i % 17 - 8", f"i / {n} - {x}, i % {n} - {y}")
    ty = "i64" if verified else "i32"
    for op, shift in [("/", x), ("%", y)]:
        src = src.replace(f"(i {op} 17) as {ty} - 8", f"(i {op} {n}) as {ty} - {shift}")
    if "17" in src or "289" not in src:
        raise ValueError("unspecialized search")
    size = 170 if kind == "wide" else n * n
    return src.replace("289", str(size)).encode()


def support(grid, labels, w):
    validate_base(w)
    return frozenset(i for i, p in enumerate(grid) if evaluate(w, *p) != labels[i])


def solve(conflicts):
    if not conflicts:
        return []
    conflicts = sorted(conflicts, key=lambda s: (len(s), sorted(s)))
    for k in range(1, 1 + len(conflicts)):
        plan = cover(conflicts, k)
        if plan is not None:
            return sorted(plan)
    raise ValueError("no cover")


def discover(binary, n, kind):
    grid, labels, _ = case(n, kind)
    rivals = {}

    def challenge(ids):
        request = " ".join(map(str, labels + ids))
        w = json.loads(
            subprocess.check_output([binary], input=request, text=True, timeout=60)
        )
        if w is None:
            return None
        d = support(grid, labels, w)
        if not d or d.intersection(ids):
            raise ValueError("invalid rival")
        rivals[d] = w
        return d

    all_ids = set(range(n * n))
    forced = [i for i in sorted(all_ids) if challenge(sorted(all_ids - {i}))]
    while challenge(plan := solve(rivals)):
        pass
    sets = [plan]
    # Every extra point must be absent from some sufficient set.
    for i in sorted(set(plan) - set(forced)):
        if all(i in s for s in sets):
            ids = sorted(all_ids - set(plan).difference(forced))
            while d := challenge(ids):
                ids.append(min(d - {i}))
            sets.append(sorted(ids))
    return {"sets": sets, "rivals": list(rivals.values())}


def run_checker(n, records, kinds=KINDS):
    if len({offsets(n, k) for k in kinds}) != 1:
        raise ValueError("incompatible coordinate maps")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        with zipfile.ZipFile(io.BytesIO(exhaustion.release())) as archive:
            archive.extractall(root)
        for name in ("verus", "rust_verify", "z3"):
            (root / "verus-x86-linux" / name).chmod(0o700)
        src = source(n, True, kinds[0])
        proof = exhaustion.verify(root, src, True)
        if (
            proof.returncode
            or proof.stdout.strip() != "verification results:: 43 verified, 0 errors"
        ):
            raise ValueError((proof.stdout, proof.stderr))
        print(n, exhaustion.digest(src), proof.stdout.strip(), flush=True)
        for kind, record in zip(kinds, records, strict=True):
            _, labels, w = case(n, kind)

            def verdict(ids, labels=labels, w=w):
                # The verified projection hashes the first six answers.
                # Interleave labels to avoid hashing six equal values.
                ordered = []
                remaining = set(ids)
                while remaining:
                    wanted = 1 - len(ordered) % 2
                    choices = [i for i in remaining if labels[i] == wanted] or sorted(
                        remaining
                    )
                    i = max(
                        sorted(choices),
                        key=lambda j: min(
                            (
                                abs(j // n - k // n) + abs(j % n - k % n)
                                for k in ordered
                            ),
                            default=0,
                        ),
                    )
                    ordered.append(i)
                    remaining.remove(i)
                pairs = [t for i in ordered for t in (i, labels[i])]
                data = " ".join(map(str, w + labels + pairs)).encode()
                return exhaustion.verdict(root / "checker", data)

            for ids in record["sets"]:
                if not verdict(ids):
                    raise ValueError("unconfirmed sufficiency")
            if verdict(record["sets"][0][1:]):
                raise ValueError("accepted incomplete plan")
            print(
                n,
                kind,
                "accepted",
                list(map(len, record["sets"])),
                "rejected deletion",
                flush=True,
            )


@lru_cache
def cuts(n):
    # Normalize the x coefficient to 1, take complements for -1.
    # Only score ties can change the order. Sample every open interval.
    grid = list(product(range(n), repeat=2))
    ties = sorted({Fraction(i, j) for i in range(1 - n, n) for j in range(1, n)})
    slopes = [ties[0] - 1, ties[-1] + 1] + [(a + b) / 2 for a, b in pairwise(ties)]
    full = (1 << (n * n)) - 1
    masks = {0, full}
    for slope in slopes:
        order = sorted(
            range(n * n),
            key=lambda i: grid[i][0] * slope.denominator + grid[i][1] * slope.numerator,
        )
        prefix = 0
        for i in order:
            prefix |= 1 << i
            masks.update([prefix, full ^ prefix])
    return masks


def thresholds(n, labels):
    f = sum(z << i for i, z in enumerate(labels))
    behaviors = {a & b for a, b in combinations_with_replacement(cuts(n), 2)}
    if f not in behaviors:
        raise ValueError("absent threshold target")
    required = [i for i in range(n * n) if f ^ (1 << i) in behaviors]
    fixed = sum(1 << i for i in required)
    remaining = [m ^ f for m in behaviors if m != f and not (m ^ f) & fixed]
    conflicts = []
    for d in sorted(remaining, key=int.bit_count):
        if not any(m & d == m for m in conflicts):
            conflicts.append(d)
    extra = solve([frozenset(i for i in range(n * n) if d >> i & 1) for d in conflicts])
    plan = sorted(required + extra)
    suite = sum(1 << i for i in plan)
    if any(m != f and not (m ^ f) & suite for m in behaviors):
        raise ValueError("insufficient threshold plan")
    return {"behaviors": len(behaviors), "essential": required, "plan": plan}


def audit(n, kind, record):
    grid, labels, _ = case(n, kind)
    sets = record["sets"]
    for ids in sets:
        if (
            ids != sorted(set(ids))
            or not ids
            or any(type(i) is not int or not 0 <= i < n * n for i in ids)
        ):
            raise ValueError("bad plan")
    conflicts = [support(grid, labels, w) for w in record["rivals"]]
    if any(not d or any(d.isdisjoint(s) for s in sets) for d in conflicts):
        raise ValueError("invalid witness")
    forced = sorted(next(iter(d)) for d in conflicts if len(d) == 1)
    if forced != sorted(set.intersection(*map(set, sets))):
        raise ValueError("unresolved essential points")
    # Independent exhaustive lower bound after stripping forced positions.
    from itertools import combinations

    extra = len(sets[0]) - len(forced)
    rest = set(range(n * n)) - set(forced)
    remaining = [d for d in conflicts if d.isdisjoint(forced)]
    if extra and any(
        all(not d.isdisjoint(choice) for d in remaining)
        for choice in combinations(rest, extra - 1)
    ):
        raise ValueError("unresolved minimum")
    return forced


def summary(n, kind, r):
    _, labels, _ = case(n, kind)
    return {
        "side": n,
        "target": kind,
        "threshold": thresholds(n, labels),
        "essential": audit(n, kind, r),
        **r,
    }


def binary_block():
    """Extra control. Restrict the 4x4 rival to the exact complementary bit."""
    from solver.adaptive import INDEX
    from solver.structure import alternative

    grid, labels, _ = case(4, "block")
    out = []
    for i in range(16):
        full = [0] * 289
        for j, p in enumerate(grid):
            full[INDEX[p]] = labels[j] ^ int(i == j)
        query = alternative(full, [[*p, full[INDEX[p]]] for p in grid])
        if query is None:
            raise ValueError("missing binary witness")
        out.append(query["alternative"])
    return out


def generate():
    records = []
    with tempfile.TemporaryDirectory() as tmp:
        binary = Path(tmp) / "search"
        for n in SIDES:
            subprocess.run(
                ["rustc", "-O", "-", "-o", binary], input=source(n, False), check=True
            )
            for kind in KINDS:
                r = discover(binary, n, kind)
                if (n, kind) == (4, "block"):
                    r["rivals"] = binary_block()
                records.append(summary(n, kind, r))
    return records


def claims(records, cases=None, summarize=summary):
    if cases is None:
        cases = product(SIDES, KINDS)
    lines = [
        "from native.Bool use all_below",
        Path("solver/specs/Lib.antt").read_text(),
        """abbrev sameGrid : List ℕ → List ℕ → ℕ → ℕ → ℕ → Bool
sameGrid w expected n a b = all_below n (λ x. all_below n (λ y.
  eqb (deep w (a + x) (b + y)) (get_or expected (x * n + y) 0)))""",
    ]
    k = 0
    for (n, kind), r in zip(cases, records, strict=True):
        if summarize(n, kind, {"sets": r["sets"], "rivals": r["rivals"]}) != r:
            raise ValueError("record drift")
        grid, _, target = case(n, kind)
        x, y = offsets(n, kind)
        predicate = "sameGrid"
        if kind == "wide":
            predicate = "wideGrid"
            lines.append("""abbrev wideGrid : List ℕ → List ℕ → ℕ → ℕ → ℕ → Bool
wideGrid w expected n a b = all_below 17 (λ x. all_below n (λ y.
  eqb (deep w (a + x) (b + y)) (get_or expected (x * n + y) 0)))""")
        for w in [target, *r["rivals"]]:
            values = [evaluate(w, *p) for p in grid]
            if (n, kind) == (4, "block") and not set(values) <= {0, 1}:
                raise ValueError("nonbinary control")
            lines.append(
                f"result{k} : {predicate} ({vector(v + 3 for v in w)}) ({vector(z + 1857 for z in values)}) {n} {8 - x} {8 - y} ≡ true\nresult{k} = refl"
            )
            k += 1
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--discover", action="store_true")
    parser.add_argument("--exhaust", action="store_true")
    args = parser.parse_args()
    if args.discover:
        print(json.dumps(generate()))
        return
    records = json.loads(DATA.read_text())
    body = claims(records)
    if args.exhaust:
        for i, n in enumerate(SIDES):
            run_checker(n, records[2 * i : 2 * i + 2])
        return
    print("Side Target Threshold(essential/minimum) ReLU(essential/minimum)")
    for r in records:
        t = r["threshold"]
        print(
            r["side"],
            r["target"],
            len(t["essential"]),
            len(t["plan"]),
            len(r["essential"]),
            len(r["sets"][0]),
        )
    check(body, header="")
    print(
        "AnTT and core",
        sum(1 + len(r["rivals"]) for r in records),
        "grids",
        exhaustion.digest(body.encode()),
    )
    check(
        body.replace("≡ true\nresult0", "≡ false\nresult0", 1), header="", reject=True
    )
    print("Rejected false grid claim")


if __name__ == "__main__":
    main()
