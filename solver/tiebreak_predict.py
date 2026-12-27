"""Use three-edit savings only to resolve tied local forecasts."""

import json
import random
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from solver import holdout_predict as prior
from solver.holdout_predict import OUT, SIZE, net, p

DATA = Path("solver/tiebreak-choices.json")
OFFSET = 1000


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
    ):
        seen.update(key(w) for w in cohort())
    for seed in (2026122614, 2026122615):
        rng = random.Random(seed)
        count = 0
        while count < SIZE:
            w = [rng.randint(-1, 1) for _ in range(15)]
            y = key(w)
            if len(set(y)) > 1 and y not in seen:
                seen.add(y)
                yield w
                count += 1


def select(i, row):
    scores = {}
    for j, votes in zip(row["top"], row["far"], strict=True):
        if len(votes) != 4:
            raise ValueError("expected four three-edit votes")
        scores[j] = sum(votes)
    best = max(scores.values())
    tied = [j for j in row["top"] if scores[j] == best]
    order = list(OUT)
    random.Random(2026140100 + OFFSET + i).shuffle(order)
    if next(j for j in order if j in scores) != row["point"]:
        raise ValueError("baseline shuffle mismatch")
    return tied, next(j for j in order if j in tied)


def predict(i, w):
    row = prior.predict(OFFSET + i, w)
    row["tied"], row["pick"] = select(i, row)
    return row


def forecasts():
    with ProcessPoolExecutor(4) as pool:
        return list(pool.map(predict, range(2 * SIZE), panels()))


if __name__ == "__main__":
    if forecasts() != json.loads(DATA.read_text()):
        raise ValueError("tie-break prediction drift")
    print("Frozen proposals and tie-breaks matched")
