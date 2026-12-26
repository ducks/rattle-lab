"""Find mandatory verification questions and replay two-sided certificates."""

import argparse
import json
import tempfile
from pathlib import Path

from repair.proof import check
from solver.adaptive import GRID, behaviors, outputs, validate_base
from solver.certificate import vector
from solver.deep import candidates, compare, evaluate
from solver.exhaustion import checker, digest, payload, verdict
from solver.pilot_report import grid, require
from solver.questions import differences, rows
from solver.run import BINARY
from solver.spikes import witnesses
from solver.structure import alternative

DATA = Path("solver/mandatory.json")
ANCHORS = [16, 272, 144, 17, 187, 192, 276, 274, 131, 287, 0, 288]
PILOT = [44, 11, 28, 12, 93, 209, 256, 0, 13]


def bases():
    pilot = json.loads(Path("solver/exhaustion-example.json").read_text())["base"]
    runs = json.loads(Path("solver/hybrid.json").read_text())["runs"]
    damaged = next(
        r["base"] for r in runs if r["case"] == 82 and r["method"] == "hybrid"
    )
    require(pilot[0] == 0 and damaged[7] == -3, "wrong damaged weights")
    return pilot, damaged


def avoid(w, blocked, start):
    """Seek a sufficient transcript avoiding blocked inputs. Return a conflict if stuck."""
    g = outputs(w)
    ids = [i for i in start if i not in blocked]
    if not ids:
        ids = [min(set(range(len(GRID))) - blocked)]
    while query := alternative(g, rows(g, ids)):
        v = query["alternative"]
        allowed = differences(g, v) - blocked
        if not allowed:
            return ids, v
        ids.append(
            max(sorted(allowed), key=lambda i: abs(g[i] - evaluate(v, *GRID[i])))
        )
    return ids, None


def classify(w, first):
    sets = [first]
    single = {}
    while blocked := set.intersection(*map(set, sets)) - single.keys():
        start = first + [i for i in (0, 288, 16, 272, 144, 84, 238) if i not in first]
        while blocked:
            ids, v = avoid(w, blocked, start)
            if v is None:
                sets.append(ids)
                break
            diff = differences(outputs(w), v)
            # A group conflict forces one choice in this transcript only.
            i = max(diff)
            if len(diff) == 1:
                single[i] = v
            blocked.remove(i)
            start = ids + [i]
    return sets, single


def discover():
    base, damaged = bases()
    pilot = [-1, *base[1:]]
    sets, forced = classify(pilot, PILOT)
    other = [2, *base[1:]]
    skip, v = avoid(other, forced.keys(), ANCHORS)
    require(v is None, "pilot requires another candidate")
    pool = behaviors(damaged)
    richest = pool[max(pool, key=lambda g: len(set(g)))]
    first, _ = avoid(richest, set(), [0, 288])
    pair, points = classify(richest, first)
    (i,) = points
    rivals = []
    for g, w in pool.items():
        if len(set(g)) == 1:
            rival = witnesses(g[0])[GRID[i]]
        elif w == richest:
            rival = points[i]
        else:
            _, rival = avoid(w, {i}, ANCHORS)
        require(rival is not None, "no common singleton")
        rivals.append(rival)
    return {
        "pilot": sets,
        "forced": forced,
        "skip": skip,
        "pair": pair,
        "point": i,
        "rivals": rivals,
    }


def audit(data):
    """Validate the lower bounds and bind upper bounds for independent replay."""
    base, damaged = bases()
    pilot = [-1, *base[1:]]
    other = [2, *base[1:]]
    pool = behaviors(damaged)
    richest = pool[max(pool, key=lambda g: len(set(g)))]
    require(richest == damaged[:7] + [2] + damaged[8:], "unexpected richest candidate")
    i = data["point"]
    require(type(i) is int and 0 <= i < len(GRID), "invalid input")
    require(data["pilot"][0] == PILOT, "wrong pilot")
    groups = [(pilot, data["pilot"]), (other, [data["skip"]]), (richest, data["pair"])]
    jobs = []
    for w, sets in groups:
        for ids in sets:
            require(
                all(type(j) is int and 0 <= j < len(GRID) for j in ids),
                "invalid transcript",
            )
            jobs.append(payload(w, rows(outputs(w), ids)))
    forced = {int(j): v for j, v in data["forced"].items()}
    require(set.intersection(*map(set, data["pilot"])) == forced.keys(), "pilot gap")
    require(not set(forced).intersection(data["skip"]), "pilot overlap")
    require(set.intersection(*map(set, data["pair"])) == {i}, "pair gap")
    claims = [(pilot, v, j) for j, v in forced.items()]
    rivals = dict(zip(pool, data["rivals"], strict=True))
    # Check every concrete parameter vector even when its behavior repeats.
    edits = [damaged] + [v for _, v in candidates(damaged)]
    require(len(set(map(tuple, edits))) == 91, "incomplete candidate pool")
    claims.extend((w, rivals[outputs(w)], i) for w in edits)
    for w, v, j in claims:
        require(0 <= j < len(GRID), "invalid singleton")
        validate_base(w)
        validate_base(v)
        a, b = grid(w), grid(v)
        require([p for p in GRID if a[p] != b[p]] == [GRID[j]], "wrong singleton")
    return claims, jobs


def claim(triples):
    lines = [
        "from native.Bool use all_below",
        Path("solver/specs/Lib.antt").read_text(),
        """abbrev single : List ℕ → List ℕ → ℕ → ℕ → Bool
single w v a b = all_below 17 (λ x. all_below 17 (λ y.
  cond (eqb x a && eqb y b) (cond (eqb (deep w x y) (deep v x y)) false true)
    (eqb (deep w x y) (deep v x y))))""",
    ]
    for k, (w, v, i) in enumerate(triples):
        x, y = GRID[i]
        lines.append(
            f"result{k} : single ({vector(a + 3 for a in w)}) ({vector(a + 3 for a in v)}) {x + 8} {y + 8} ≡ true\nresult{k} = refl"
        )
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--discover", action="store_true")
    parser.add_argument("--compare", action="store_true")
    args = parser.parse_args()
    if args.discover:
        print(json.dumps(discover()))
        return
    data = json.loads(DATA.read_text())
    claims, jobs = audit(data)
    if args.compare:
        with tempfile.TemporaryDirectory() as root:
            for w, v, _ in claims:
                for weights in (w, v):
                    base = weights.copy()
                    base[0] = 0 if weights[0] else 1
                    g = outputs(weights)
                    patch = compare(
                        BINARY.resolve(),
                        Path(root) / "request",
                        base,
                        rows(g, range(len(g))),
                    )
                    require(
                        patch is not None and outputs(patch) == g, "Rattle mismatch"
                    )
        print("Rattle deep full-grid comparisons", 2 * len(claims))
        return
    body = claim(claims)
    check(body, header="")
    print(
        "AnTT and core",
        len(claims),
        "singleton claims",
        digest(body.encode()),
        flush=True,
    )
    w, v, i = claims[-1]
    check(claim([(w, v, (i + 1) % len(GRID))]), header="", reject=True)
    print("Rejected misplaced singleton", flush=True)
    with checker() as (binary, source, summary):
        print(summary, source, flush=True)
        for job in jobs:
            require(verdict(binary, job), "insufficient transcript")
            print(
                "Sufficient",
                (len(job.split()) - 15 - len(GRID)) // 2,
                digest(job),
                flush=True,
            )
        subset = [j for j in data["pair"][0] if j != i]
        damaged = bases()[1]
        pool = behaviors(damaged)
        g = max(pool, key=lambda g: len(set(g)))
        require(
            not verdict(binary, payload(pool[g], rows(g, subset))),
            "accepted missing singleton",
        )
        print("Rejected transcript missing", GRID[i])


if __name__ == "__main__":
    main()
