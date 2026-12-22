"""Connect signed networks to the proved search model and test the boundary."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from ollo.forward import forward
from repair.inverse import branches, interval, solve
from repair.proof import check
from repair.run import DIGEST, REV, benchmark, visible
from repair.synthesis import synthesize

THEORY = Path(__file__).with_name("Complete.antt")


def normalize(prefix, j, row):
    """Encode output + 462 as e ± d * max(0, b ± a*k - c), k = weight + 3."""
    x, y, target = row
    offset = 462
    for i in range(0, len(prefix) - 1, 4):
        a, b, c, d = prefix[i : i + 4]
        activation = max(0, a * x + b * y + c)
        if i != j // 4 * 4:
            offset += d * activation
    if j == len(prefix) - 1:
        return True, True, 1, 0, 0, 1, offset - 3, target + 462
    offset += prefix[-1]
    i = j // 4 * 4
    a, b, c, d = prefix[i : i + 4]
    if j == i + 3:
        activation = max(0, a * x + b * y + c)
        return True, True, 1, 0, 0, activation, offset - 3 * activation, target + 462
    slope = (x, y, 1)[j - i]
    intercept = a * x + b * y + c - (prefix[j] + 3) * slope
    return (
        slope >= 0,
        d >= 0,
        abs(slope),
        max(0, intercept),
        max(0, -intercept),
        abs(d),
        offset,
        target + 462,
    )


def value(r, k):
    up, plus, a, b, c, d, e, _ = r
    hidden = max(0, b + (a if up else -a) * k - c)
    return max(0, e + (d if plus else -d) * hidden)


def differential(base, budget, rows):
    """Test-only enumeration, independent of synthesis."""
    counts = Counter()
    first = None
    for prefix, j in branches(tuple(base), budget):
        counts["branches"] += 1
        feasible = set(range(7)) - {prefix[j] + 3}
        for row in rows:
            r = normalize(prefix, j, row)
            if min(r[2:]) < 0:
                raise ValueError("outside shifted domain")
            lo, hi = interval(prefix, j, *row)
            for k in range(7):
                patch = (*prefix[:j], k - 3, *prefix[j + 1 :])
                actual = forward(patch, *row[:2])
                if value(r, k) != actual + 462 or (lo <= k - 3 <= hi) != (
                    actual == row[2]
                ):
                    raise ValueError("row boundary mismatch")
                if actual != row[2]:
                    feasible.discard(k)
                counts["comparisons"] += 1
        if feasible and first is None:
            first = (*prefix[:j], min(feasible) - 3, *prefix[j + 1 :])
    try:
        result = solve(base, budget, rows).patch
    except ValueError as error:
        if str(error) != "no consistent edit":
            raise
        result = None
    if result != first:
        raise ValueError("search mismatch")
    counts["solved" if result else "impossible"] += 1
    return counts


def row_term(r):
    fields = ["up", "plus", "a", "b", "c", "d", "e", "label"]
    return (
        "record { "
        + "; ".join(f"{k} = {str(v).lower()}" for k, v in zip(fields, r, strict=True))
        + " }"
    )


def switch(var, items):
    result = items[-1]
    for i in reversed(range(len(items) - 1)):
        result = f"cond (eqb {var} {i}) ({items[i]}) ({result})"
    return result


def instance(name, base, budget, rows):
    # Compress identical row functions. Illegal branches are masked by allowed.
    functions = {}
    checks = []
    slots = [{} for _ in base]
    for prefix, j in branches(base, budget):
        slot = next((i + 1 for i, (a, b) in enumerate(zip(prefix, base)) if a != b), 0)
        v = prefix[slot - 1] + 3 if slot else 0
        terms = [row_term(normalize(prefix, j, r)) for r in rows]
        body = switch("m", terms)
        f = functions.setdefault(body, f"{name}Row{len(functions)}")
        slots[slot].setdefault(v, {})[j] = f
        for m, row in enumerate(rows):
            lo, hi = interval(prefix, j, *row)
            lo, hi = max(0, lo + 3), min(6, hi + 3)
            if lo > hi:
                lo, hi = 7, 6
            ident = f"{name}Span{len(checks)}"
            checks.append(f"""
{ident} : all_below 7 (λ k. sameBit (inside (record {{ lo = {lo}; hi = {hi} }}) k) (hit ({f} {m}) k)) ≡ true
{ident} = refl
""")
    default = next(iter(functions.values()))

    def by_position(entries):
        return switch("j", [entries.get(j, default) for j in range(len(base))])

    def by_value(entries):
        return switch(
            "v",
            [by_position(entries[v]) if v in entries else default for v in range(7)],
        )

    dispatch = switch("s", [by_value(entries) for entries in slots])
    code = "".join(
        f"abbrev {f} : Rows\n{f} m = {body}\n" for body, f in functions.items()
    )
    return (
        code
        + "".join(checks)
        + f"""
abbrev {name} : Problem
{name} = record {{ width = {len(base)}; count = {len(rows)}; two = {str(budget == 2).lower()};
  base = λ i. {switch("i", [str(v + 3) for v in base])};
  rows = λ s v j. {dispatch} }}
"""
    )


def examples():
    public = json.loads(Path("ollo/practice.json").read_text())
    base = tuple(public["base"])
    rows = visible(public)[:3]
    zero = (0,) * 5
    two = [(-1, 0, 0), (0, 0, 0), (1, 0, 9)]
    return (
        """
abbrev sameBit : Bool → Bool → Bool
sameBit a b = cond a b (not b)
"""
        + instance("bias", base, 1, rows)
        + instance("both", zero, 2, two)
        + instance("insufficient", zero, 1, two)
        + """
biasHit : found bias ≡ true
biasHit = refl
biasRepair : solve bias ≡ single 2 2
biasRepair = refl
bothHit : found both ≡ true
bothHit = refl
bothRepair : solve both ≡ pairEdit 0 6 3 6
bothRepair = refl
impossible : found insufficient ≡ false
impossible = refl
startEmpty : success both (λ _. false) ≡ true
startEmpty = refl
failClosed : success insufficient (λ _. false) ≡ false
failClosed = refl
"""
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ollo", type=Path)
    args = parser.parse_args()
    theory = THEORY.read_text()
    examples_text = examples()
    check(examples_text, header=theory)
    # Simulate a bug that only searches slot zero, keeping the full problem.
    bad = "result0 : anyHit 1 (trySlot both) ≡ true\nresult0 = refl\n"
    check(examples_text + bad, header=theory, reject=True)
    report = {
        "rattle": Path("repair/revision").read_text().strip(),
        "project_sha256": hashlib.sha256((theory + examples_text).encode()).hexdigest(),
        "antt": "passed",
        "antt_core_native_nat": "passed",
        "one_slot_mutation": "TypeMismatch: in `result0`",
        "checked_intervals": examples_text.count(" : all_below 7 (λ k. sameBit"),
    }
    if args.ollo:
        initial = Counter()
        later = Counter()
        for case in benchmark(args.ollo):
            for i, (_, rows, _) in enumerate(synthesize(case)):
                counts = differential(case["base"], case["edits"], rows)
                (later if i else initial).update(counts)
        report.update(ollo=REV, suite=DIGEST, initial=initial, refinements=later)
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
