"""Freeze whole-group and earlier predictions without full discovery."""

import json
import random
from functools import cache
from pathlib import Path

from solver import pair_predict as prior
from solver.pair_predict import OLD, OUT, neighborhood, p, scores, simplest
from solver.plateau_predict import plan

DATA = Path("solver/group-choices.json")
RULES = ("group", "pair", "single")


def panels():
    def key(w):
        return tuple(p.evaluate(w, *xy) for xy in p.GRID)

    seen = {key(w) for batch, _ in p.BATCHES for w in batch()}
    seen.update(key(w) for w in prior.cohort())
    for seed in (2026122602, 2026122603):
        rng = random.Random(seed)
        count = 0
        while count < 24:
            w = [rng.randint(-1, 1) for _ in range(15)]
            y = key(w)
            if len(set(y)) > 1 and y not in seen:
                seen.add(y)
                yield w
                count += 1


def group_scores(ds):
    # Outside-only errors cannot affect the old-domain guarantee.
    visible = simplest([d for d in ds if d & OLD])

    @cache
    def cost(remaining):
        return len(plan(simplest([d & OLD for d in remaining])))

    baseline = cost(tuple(visible))
    gains = [0] * 289
    for j in OUT:
        gains[j] = baseline - 1 - cost(tuple(d for d in visible if not d >> j & 1))
    cost.cache_clear()
    return baseline, gains


def predict(i, w):
    labels = [p.evaluate(w, *xy) for xy in p.GRID]
    ds = [p.mask(labels, v) for n in (1, 2) for v in neighborhood(w, 1, n)]
    if len(ds) != 450:
        raise ValueError("neighbor count drift")
    single, pair = scores([d for d in simplest(ds) if d & OLD])
    baseline, group = group_scores(ds)
    order = list(OUT)
    random.Random(2026122700 + 100 + i).shuffle(order)
    row = {"code": p.encode(w), "local_min": baseline}
    for name, values in zip(RULES, (group, pair, single), strict=True):
        best = max(values[j] for j in OUT)
        top = [j for j in order if values[j] == best]
        row[name] = {"point": top[0], "peak": best, "top": sorted(top)}
    return row


def forecasts():
    return [predict(i, w) for i, w in enumerate(panels())]


if __name__ == "__main__":
    if forecasts() != json.loads(DATA.read_text()):
        raise ValueError("group forecast drift")
    print("Frozen decisions matched")
