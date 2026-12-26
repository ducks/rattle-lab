"""Pre-discovery choices using only one- and two-edit competitors."""

import json
import random
from pathlib import Path

from solver import plateau as p
from solver.plateau_predict import neighborhood, simplest

OLD = (1 << 49) - 1
OUT = range(49, 289)
CHOICES = Path("solver/pair-choices.json")


def cohort():
    rng = random.Random(2026122601)

    def key(w):
        return tuple(p.evaluate(w, *xy) for xy in p.GRID)

    seen = {key(w) for batch, _ in p.BATCHES for w in batch()}
    result = []
    while len(result) < 24:
        w = [rng.randint(-1, 1) for _ in range(15)]
        y = key(w)
        if len(set(y)) > 1 and y not in seen:
            result.append(w)
            seen.add(y)
    return result


def scores(ds):
    single = [0] * 289
    pair = [0] * 289
    for i, d in enumerate(ds):
        for j in p.bits(d & ~OLD):
            single[j] += 1
        for e in ds[:i]:
            if not d & e & OLD:
                for j in p.bits(d & e & ~OLD):
                    pair[j] += 1
    return single, pair


def predict(index, w):
    labels = [p.evaluate(w, *xy) for xy in p.GRID]
    ds = [p.mask(labels, v) for edits in (1, 2) for v in neighborhood(w, 1, edits)]
    if len(ds) != 450:
        raise ValueError("neighborhood size drift")
    local = [d for d in simplest(ds) if d & OLD]
    order = list(OUT)
    random.Random(2026122700 + index).shuffle(order)
    single, pair = scores(local)

    def pick(values):
        j = max(order, key=values.__getitem__)
        return {
            "point": j,
            "peak": values[j],
            "ties": sum(values[i] == values[j] for i in OUT),
        }

    return {
        "code": p.encode(w),
        "sets": len(local),
        "single": pick(single),
        "pair": pick(pair),
    }


def forecasts():
    return [predict(i, w) for i, w in enumerate(cohort())]


if __name__ == "__main__":
    if forecasts() != json.loads(CHOICES.read_text()):
        raise ValueError("forecast drift")
    print("Frozen choices matched")
