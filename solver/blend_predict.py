"""Compare lexicographic selection with averaging all twenty votes."""

import json
import random
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from solver import replication_predict as previous
from solver.holdout_predict import OUT, holdout, neighborhood, net, p
from solver.replication_predict import SIZE, original, prior

DATA = Path("solver/blend-choices.json")


def panels():
    def key(w):
        return tuple(p.evaluate(w, *xy) for xy in p.GRID)

    seen = {key(w) for batch, _ in p.BATCHES for w in batch()}
    for cohort in (
        net.previous.group.prior.cohort,
        net.previous.group.panels,
        net.previous.panels,
        net.panels,
        prior.prior.prior.panels,
        prior.prior.panels,
        prior.panels,
        original.panels,
        previous.panels,
    ):
        seen.update(key(w) for w in cohort())
    for seed in (2026122618, 2026122619):
        rng = random.Random(seed)
        count = 0
        while count < SIZE:
            w = [rng.randint(-1, 1) for _ in range(15)]
            y = key(w)
            if len(set(y)) > 1 and y not in seen:
                seen.add(y)
                yield w
                count += 1


def index(i):
    return previous.index(i) + 3000


def select(i, local, far):
    order = list(OUT)
    random.Random(2026140100 + index(i)).shuffle(order)
    pairs = dict(zip(OUT, zip(local, far, strict=True), strict=True))
    best = max(pairs.values())
    peak = max(map(sum, pairs.values()))
    base = [j for j in OUT if pairs[j] == best]
    blend = [j for j in OUT if sum(pairs[j]) == peak]
    return {
        "top": base,
        "tied": blend,
        "point": next(j for j in order if j in base),
        "pick": next(j for j in order if j in blend),
    }


def predict(i, w):
    seed = index(i)
    labels = [p.evaluate(w, *xy) for xy in p.GRID]
    ds = [p.mask(labels, v) for n in (1, 2) for v in neighborhood(w, 1, n)]
    rng = random.Random(2026140000 + seed)
    trials = [net.group_scores(rng.sample(ds, 225))[1] for _ in range(16)]
    rivals = [p.mask(labels, v) for v in holdout(w, seed)]
    checks = [net.group_scores(rivals[k : k + 225])[1] for k in range(0, 900, 225)]
    local = [sum(t[j] for t in trials) for j in OUT]
    far = [sum(t[j] for t in checks) for j in OUT]
    return {"code": p.encode(w), "local": local, "far": far, **select(i, local, far)}


def forecasts():
    with ProcessPoolExecutor(6) as pool:
        return list(pool.map(predict, range(2 * SIZE), panels()))


if __name__ == "__main__":
    if forecasts() != json.loads(DATA.read_text()):
        raise ValueError("blend forecast drift")
    print("Both panels reproduced the frozen choices")
