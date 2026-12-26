"""Separate sufficiency and cost transfer at the first repeated minimum."""

import hashlib
import json
import subprocess
from collections import Counter
from pathlib import Path

from repair.proof import check
from solver import plateau as p

TERM = Path("solver/Interval.antt")
DATA = Path("solver/interval.json")


def theorem():
    source = TERM.read_text()
    check(source, header="")
    print(
        "AnTT and core passed", hashlib.sha256(source.encode()).hexdigest(), flush=True
    )
    for old, new, arg in [
        ("forces f g b k s → floorCost", "forces f g a k s → floorCost", "x"),
        ("floorCost f g a b k →", "floorCost f g a a k →", "(t i)"),
    ]:
        if source.count(old) != 1:
            raise ValueError("ambiguous premise mutation")
        # Nested argument mismatches have a different diagnostic from failed refl.
        expected = (
            f"TypeMismatch: expected type `a {arg} ≡ true`, "
            f"but this has type `b {arg} ≡ true` (in `result0`)"
        )
        try:
            check(source.replace(old, new), header="")
        except RuntimeError as error:
            if expected not in str(error).splitlines()[0]:
                raise
            print("Rejected", new, expected, flush=True)
        else:
            raise ValueError("weakened premise passed")


def counterexample(w, tests, answer):
    if answer == "ok":
        return None
    code = int(answer)
    v = p.decode(code)
    labels = [p.evaluate(w, *point) for point in p.GRID]
    differences = p.mask(labels, v)
    if not differences or any(differences >> i & 1 for i in tests):
        raise ValueError("invalid endpoint counterexample")
    i = next(p.bits(differences))
    return {
        "code": code,
        "point": list(p.GRID[i]),
        "target": labels[i],
        "rival": p.evaluate(v, *p.GRID[i]),
    }


def check_pairs(rows):
    """Post-hoc: does the rival actually match the entire early square?"""
    prefix = (
        "from native.Bool use all_below\n" + Path("solver/specs/Lib.antt").read_text()
    )
    claims = []
    for case in rows:
        gap = case.get("counterexample")
        if gap is None:
            continue
        side = case["side"]
        offset = 8 - side // 2
        x, y = gap["point"]
        if not side // 2 < max(abs(x), abs(y)) <= 8 or gap["target"] == gap["rival"]:
            raise ValueError("not a new disagreement outside the early square")
        i = len(claims)
        w, v = [
            p.vector(a + 3 for a in p.decode(c))
            for c in (case["target_code"], gap["code"])
        ]
        claims.append(f"""
abbrev target{i} : List ℕ
target{i} = {w}
abbrev rival{i} : List ℕ
rival{i} = {v}
same{i} : all_below {side} (λ u. all_below {side} (λ v.
  eqb (deep target{i} (u + {offset}) (v + {offset}))
      (deep rival{i} (u + {offset}) (v + {offset})))) ≡ true
same{i} = refl
want{i} : deep target{i} {x + 8} {y + 8} ≡ {gap["target"] + 1857}
want{i} = refl
got{i} : deep rival{i} {x + 8} {y + 8} ≡ {gap["rival"] + 1857}
got{i} = refl
result{i} : eqb (deep target{i} {x + 8} {y + 8}) (deep rival{i} {x + 8} {y + 8}) ≡ false
result{i} = refl
""")
    if not claims:
        raise ValueError("no negative control")
    body = prefix + "".join(claims)
    check(body, header="")
    check(
        prefix + claims[0].replace("≡ false\nresult0", "≡ true\nresult0"),
        header="",
        reject=True,
    )
    print(
        "AnTT and core checked",
        len(claims),
        "whole-square pairs",
        hashlib.sha256(body.encode()).hexdigest(),
    )
    print("Rejected agreement at the disputed point")


def witness_cost(w, row, side):
    labels = [p.evaluate(w, *point) for point in p.GRID]
    conflicts = [p.mask(labels, p.decode(c)) for c in row["rivals"]]
    if any(not (d & ((1 << (side * side)) - 1)) for d in conflicts):
        raise ValueError("rival agrees throughout early domain")
    return p.minimum([list(p.bits(d)) for d in conflicts])


def first_tie(counts):
    return next((j for j, c in enumerate(counts[:-1]) if c == counts[j + 1]), None)


def score(batch, path):
    records = json.loads(path.read_text())
    p.lower(records, batch)
    for index, (w, row) in enumerate(zip(batch(), records, strict=True)):
        if len(row) != len(p.SIDES):
            raise ValueError("missing domain")
        counts = [len(item["tests"]) for item in row]
        case = {
            "batch": batch.__name__,
            "index": index,
            "target_code": p.encode(w),
            "counts": counts,
        }
        j = first_tie(counts)
        if j is not None:
            ids = row[j]["tests"]
            side = p.SIDES[j]
            k = len(ids)
            cost = witness_cost(w, row[j], side)
            request = " ".join(map(str, [p.encode(w), k, *ids]))
            reply = subprocess.check_output(
                [p.SEARCH, "endpoint"], input=request, text=True
            ).strip()
            rival = counterexample(w, ids, reply)
            stable = all(c == k for c in counts[j:])
            if cost > k or (cost == k and rival is None and not stable):
                raise ValueError("certificate contradicts recorded minima")
            case.update(
                side=side,
                tests=ids,
                witness_cost=cost,
                counterexample=rival,
                stable=stable,
            )
        yield case


def report():
    rows = []
    for batch, path in p.BATCHES[1:]:
        counts = Counter()
        for case in score(batch, path):
            rows.append(case)
            if "side" not in case:
                counts["no tie"] += 1
            else:
                upper = case["counterexample"] is None
                lower = case["witness_cost"] == len(case["tests"])
                key = f"upper={upper} lower={lower} stable={case['stable']}"
                counts[key] += 1
        print(batch.__name__, json.dumps(counts, sort_keys=True), flush=True)
    return rows


if __name__ == "__main__":
    theorem()
    rows = report()
    if rows != json.loads(DATA.read_text()):
        raise ValueError("interval replay drift")
    print("Interval records matched")
    check_pairs(rows)
