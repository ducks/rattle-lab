"""Freeze the optional purchase decision using only local predictions."""

import json
import random
from pathlib import Path

from solver import net_predict as net
from solver.net_predict import OUT, neighborhood, p

DATA = Path("solver/abstain-choices.json")
THRESHOLDS = {"positive": 1, "nonnegative": 0, "quarter": 4}


def panels():
    def key(w):
        return tuple(p.evaluate(w, *xy) for xy in p.GRID)

    seen = {key(w) for batch, _ in p.BATCHES for w in batch()}
    for cohort in (
        net.previous.group.prior.cohort,
        net.previous.group.panels,
        net.previous.panels,
        net.panels,
    ):
        seen.update(key(w) for w in cohort())
    for seed in (2026122608, 2026122609):
        rng = random.Random(seed)
        count = 0
        while count < 24:
            w = [rng.randint(-1, 1) for _ in range(15)]
            y = key(w)
            if len(set(y)) > 1 and y not in seen:
                seen.add(y)
                yield w
                count += 1


def decisions(total):
    return {name: total >= threshold for name, threshold in THRESHOLDS.items()}


def forecasts():
    rows = []
    for i, w in enumerate(panels()):
        labels = [p.evaluate(w, *xy) for xy in p.GRID]
        ds = [p.mask(labels, v) for n in (1, 2) for v in neighborhood(w, 1, n)]
        gains = net.sample_scores(ds, 2026122900 + i)
        order = list(OUT)
        random.Random(2026123100 + i).shuffle(order)
        j = max(order, key=gains.__getitem__)
        rows.append(
            {
                "code": p.encode(w),
                "sum": gains[j],
                "point": j,
                "top": [t for t in OUT if gains[t] == gains[j]],
                "buy": decisions(gains[j]),
            }
        )
    return rows


if __name__ == "__main__":
    if forecasts() != json.loads(DATA.read_text()):
        raise ValueError("forecast drift")
    print("Both panels matched")
