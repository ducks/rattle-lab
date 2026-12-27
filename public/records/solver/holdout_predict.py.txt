"""Keep local selection fixed and ask disjoint three-edit groups about losses."""

import json
import random
from pathlib import Path

from solver import disagreement_predict as prior
from solver.disagreement_predict import OUT, neighborhood, net, p

DATA = Path("solver/holdout-choices.json")
SIZE = 48


def panels():
    def key(w):
        return tuple(p.evaluate(w, *xy) for xy in p.GRID)

    seen = {key(w) for batch, _ in p.BATCHES for w in batch()}
    for cohort in (
        net.previous.group.prior.cohort,
        net.previous.group.panels,
        net.previous.panels,
        net.panels,
        prior.prior.panels,
        prior.panels,
    ):
        seen.update(key(w) for w in cohort())
    for seed in (2026122612, 2026122613):
        rng = random.Random(seed)
        count = 0
        while count < SIZE:
            w = [rng.randint(-1, 1) for _ in range(15)]
            y = key(w)
            if len(set(y)) > 1 and y not in seen:
                seen.add(y)
                yield w
                count += 1


def holdout(w, i):
    pool = list(neighborhood(w, 1, 3))
    if len(pool) != 3640:
        raise ValueError("three-edit pool drift")
    return random.Random(2026140200 + i).sample(pool, 900)


def predict(i, w):
    labels = [p.evaluate(w, *xy) for xy in p.GRID]
    ds = [p.mask(labels, v) for n in (1, 2) for v in neighborhood(w, 1, n)]
    rng = random.Random(2026140000 + i)
    trials = [net.group_scores(rng.sample(ds, 225))[1] for _ in range(16)]
    totals = [sum(col) for col in zip(*trials, strict=True)]
    order = list(OUT)
    random.Random(2026140100 + i).shuffle(order)
    j = max(order, key=totals.__getitem__)
    top = [t for t in OUT if totals[t] == totals[j]]
    far = [p.mask(labels, v) for v in holdout(w, i)]
    checks = [net.group_scores(far[k : k + 225])[1] for k in range(0, 900, 225)]
    return {
        "code": p.encode(w),
        "point": j,
        "sum": totals[j],
        "top": top,
        "votes": [[s[t] for s in trials] for t in top],
        "far": [[s[t] for s in checks] for t in top],
    }


def forecasts():
    from concurrent.futures import ProcessPoolExecutor

    with ProcessPoolExecutor(4) as pool:
        return list(pool.map(predict, range(2 * SIZE), panels()))


if __name__ == "__main__":
    if forecasts() != json.loads(DATA.read_text()):
        raise ValueError("holdout prediction drift")
    print("Frozen local and holdout votes matched")
