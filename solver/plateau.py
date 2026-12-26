"""Score frozen onset forecasts against exact ternary network sweeps."""

import argparse
import json
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from repair.proof import check
from solver.certificate import vector
from solver.grid_comparison import DATA as EARLY
from solver.plateau_filter import fresh, survives
from solver.plateau_predict import (
    GRID,
    SIDES,
    bits,
    evaluate,
    forecasts,
    onset,
    plan,
    targets,
)
from solver.plateau_stress import stress
from solver.saturation import DATA as LATE
from solver.saturation import minimum

DATA = Path("solver/plateau.json")
FORECAST = Path("solver/plateau-forecast.json")


def encode(w):
    if len(w) != 15 or any(type(x) != int or abs(x) > 1 for x in w):
        raise ValueError("invalid ternary weights")
    return sum((x + 1) * 3**i for i, x in enumerate(w))


def mask(labels, w):
    return sum(1 << j for j, z in enumerate(labels) if evaluate(w, *GRID[j]) != z)


def generate(lines, batch=targets):
    for w, line in zip(batch(), lines, strict=True):
        labels = [evaluate(w, *p) for p in GRID]
        result = []
        for n, rivals in zip(SIDES, json.loads(line), strict=True):
            conflicts = {mask(labels[: n * n], v): encode(v) for v in rivals}
            order = sorted(conflicts, key=lambda d: (d.bit_count(), d))
            # Keep only witnesses needed to exclude a cheaper plan.
            used = []
            while True:
                ids = plan(used)
                chosen = sum(1 << i for i in ids)
                missing = next((d for d in order if not d & chosen), None)
                if missing is None:
                    break
                used.append(missing)
            result.append({"tests": ids, "rivals": [conflicts[d] for d in used]})
        yield result


def decode(code):
    if type(code) != int or not 0 <= code < 3**15:
        raise ValueError("invalid rival code")
    return [(code // (3**j)) % 3 - 1 for j in range(15)]


def payload(records, batch=targets):
    lines = []
    for w, row in zip(batch(), records, strict=True):
        line = [encode(w)]
        for n, item in zip(SIDES, row, strict=True):
            ids = item["tests"]
            if (
                not ids
                or len(set(ids)) != len(ids)
                or any(type(i) != int or not 0 <= i < n * n for i in ids)
            ):
                raise ValueError("invalid tests")
            line.extend([len(ids), *ids])
        lines.append(" ".join(map(str, line)))
    return "\n".join(lines) + "\n"


SECOND = Path("solver/plateau-second.json")
SEARCH = Path("target/plateau")
STRESS = Path("solver/plateau-stress.json")
BATCHES = [(targets, DATA), (fresh, SECOND), (stress, STRESS)]


def lower(records, batch):
    payload(records, batch)
    for w, row in zip(batch(), records, strict=True):
        labels = [evaluate(w, *p) for p in GRID]
        for n, item in zip(SIDES, row, strict=True):
            conflicts = [
                set(bits(mask(labels[: n * n], decode(c)))) for c in item["rivals"]
            ]
            if any(d.isdisjoint(item["tests"]) for d in conflicts):
                raise ValueError("uncovered rival")
            if minimum(conflicts) != len(item["tests"]):
                raise ValueError("minimum gap")


def score(records, batch, predictions=None):
    differences = {}
    outcomes = Counter()
    spent = 0
    grids = set()
    constants = 0
    for i, (w, row) in enumerate(zip(batch(), records, strict=True)):
        g = tuple(evaluate(w, *p) for p in GRID)
        grids.add(g)
        constants += len(set(g)) == 1
        counts = [len(item["tests"]) for item in row]
        actual = onset(counts)
        repeat = next(
            (j for j in range(len(counts) - 1) if counts[j] == counts[j + 1]),
            len(counts) - 1,
        )
        spent += min(len(counts), repeat + 2)
        estimates = {"repeat": repeat}
        if predictions is not None:
            estimates["first"] = 0
            for name in ("one", "two"):
                estimates[name] = onset(predictions[i][name])
        for name, p in estimates.items():
            differences.setdefault(name, []).append(p - actual)
        keep = repeat < len(counts) - 1 and survives(
            w, [decode(c) for c in row[repeat]["rivals"]], counts[repeat]
        )
        outcomes[
            ("kept" if keep else "abstained")
            + ("_correct" if repeat == actual else "_early")
        ] += 1
    return {
        "unique": len(grids),
        "constant": constants,
        "prefix_grids": spent,
        "filter": dict(outcomes),
        "scores": {
            name: {
                "exact": ds.count(0),
                "early": sum(d < 0 for d in ds),
                "late": sum(d > 0 for d in ds),
                "mae": round(sum(map(abs, ds)) / len(ds), 3),
            }
            for name, ds in differences.items()
        },
    }


def controls(predictions):
    rows = json.loads(EARLY.read_text()) + json.loads(LATE.read_text())
    for name, p in predictions.items():
        group = [r for r in rows if r["target"] == name]
        sides = [r["side"] for r in group]
        counts = [len(r["sets"][0]) for r in group]
        print(
            name,
            "two-edit forecast",
            sides[onset(p["two"])],
            "actual",
            sides[onset(counts)],
        )


def models():
    lines = [
        "from native.Bool use all_below",
        Path("solver/specs/Lib.antt").read_text(),
        """abbrev matchesTarget : List ℕ → List ℕ → Bool
matchesTarget w expected = all_below 17 (λ x. all_below 17 (λ y.
  eqb (deep w x y) (get_or expected (x * 17 + y) 0)))""",
    ]
    for i, w in enumerate(targets() + fresh() + stress()):
        labels = vector(evaluate(w, *p) + 1857 for p in sorted(GRID))
        lines.append(
            f"result{i} : matchesTarget ({vector(v + 3 for v in w)}) ({labels}) ≡ true\nresult{i} = refl"
        )
    body = "\n".join(lines) + "\n"
    check(body, header="")
    check(
        "\n".join(lines[:4]).replace("≡ true\nresult0", "≡ false\nresult0", 1),
        header="",
        reject=True,
    )
    print("AnTT and core checked 72 target grids. Rejected flipped claim.")


def reject_shortened(records):
    # Remove one test on the largest domain. The first target is constant.
    line = payload(records).splitlines()[0].split()
    last = len(records[0][-1]["tests"])
    line[-last - 1] = str(last - 1)
    run = subprocess.run(
        [SEARCH, "verify"],
        input=" ".join(line[:-1]),
        text=True,
        capture_output=True,
        check=False,
    )
    if not run.returncode or f"target {line[0]}, radius 8" not in run.stderr:
        raise ValueError("missing counterexample after deletion")
    print("Rejected shortened suite at radius 8")


def exhaust(batch, path):
    records = json.loads(path.read_text())
    run = subprocess.check_output(
        [SEARCH, "verify"], input=payload(records, batch), text=True
    )
    if run.splitlines() != [f"{encode(w)} ok" for w in batch()]:
        raise ValueError("missing verification")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--discover", action="store_true")
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    predicted = json.loads(FORECAST.read_text())
    if predicted != forecasts():
        raise ValueError("forecast drift")
    controls(predicted["controls"])
    for batch, path in BATCHES:
        records = json.loads(path.read_text())
        lower(records, batch)
        if args.discover:
            raw = subprocess.check_output(
                [SEARCH, "discover"],
                input=" ".join(map(str, map(encode, batch()))),
                text=True,
            )
            if list(generate(raw.splitlines(), batch)) != records:
                raise ValueError("discovery drift")
            print(path, "rediscovered")
        print(
            path,
            json.dumps(
                score(records, batch, predicted["fresh"] if batch is targets else None),
                sort_keys=True,
            ),
            flush=True,
        )
    if args.verify:
        with ThreadPoolExecutor(max_workers=3) as pool:
            jobs = [
                (path, pool.submit(exhaust, batch, path)) for batch, path in BATCHES
            ]
            reject_shortened(json.loads(DATA.read_text()))
            models()
            for path, job in jobs:
                job.result()
                print(path, "exhaustion passed")


if __name__ == "__main__":
    main()
