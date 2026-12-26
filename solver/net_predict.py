"""Predict net savings before discovery using fixed subsamples."""

import json
import random
from pathlib import Path

from solver import switch_predict as previous
from solver.group_predict import OUT, group_scores, neighborhood, p, predict

DATA = Path("solver/net-choices.json")
RULES = ("sample", "switch", "group", "pair", "single")


def panels():
    def key(w):
        return tuple(p.evaluate(w, *xy) for xy in p.GRID)

    seen = {key(w) for batch, _ in p.BATCHES for w in batch()}
    for cohort in (previous.group.prior.cohort, previous.group.panels, previous.panels):
        seen.update(key(w) for w in cohort())
    for seed in (2026122606, 2026122607):
        rng = random.Random(seed)
        count = 0
        while count < 24:
            w = [rng.randint(-1, 1) for _ in range(15)]
            y = key(w)
            if len(set(y)) > 1 and y not in seen:
                seen.add(y)
                yield w
                count += 1


def sample_scores(ds, seed):
    if len(ds) != 450:
        raise ValueError("neighbor count drift")
    rng = random.Random(seed)
    total = [0] * 289
    for _ in range(16):
        _, gains = group_scores(rng.sample(ds, 225))
        for j in OUT:
            total[j] += gains[j]
    return total


def forecasts():
    rows = []
    for i, w in enumerate(panels()):
        c = predict(200 + i, w)
        c["branch"] = previous.branch(c["group"]["peak"])
        labels = [p.evaluate(w, *xy) for xy in p.GRID]
        ds = [p.mask(labels, v) for n in (1, 2) for v in neighborhood(w, 1, n)]
        gains = sample_scores(ds, 2026122800 + i)
        order = list(OUT)
        random.Random(2026122700 + 100 + 200 + i).shuffle(order)
        j = max(order, key=gains.__getitem__)
        c["sample"] = {
            "point": j,
            "sum": gains[j],
            "top": [t for t in OUT if gains[t] == gains[j]],
        }
        rows.append(c)
    return rows


def choice(c, key):
    return c[c["branch"] if key == "switch" else key]


if __name__ == "__main__":
    if forecasts() != json.loads(DATA.read_text()):
        raise ValueError("prediction drift")
    print("Both panels matched")
