"""Record disagreement before full discovery, keeping the sampled predictor."""

import json
import random
from pathlib import Path

from solver import abstain_predict as prior
from solver.abstain_predict import OUT, neighborhood, net, p

DATA = Path("solver/disagreement-choices.json")


def panels():
    def key(w):
        return tuple(p.evaluate(w, *xy) for xy in p.GRID)

    seen = {key(w) for batch, _ in p.BATCHES for w in batch()}
    for cohort in (
        net.previous.group.prior.cohort,
        net.previous.group.panels,
        net.previous.panels,
        net.panels,
        prior.panels,
    ):
        seen.update(key(w) for w in cohort())
    for seed in (2026122610, 2026122611):
        rng = random.Random(seed)
        count = 0
        while count < 24:
            w = [rng.randint(-1, 1) for _ in range(15)]
            y = key(w)
            if len(set(y)) > 1 and y not in seen:
                seen.add(y)
                yield w
                count += 1


def disagreement(votes):
    if len(votes) != 16:
        raise ValueError("expected sixteen votes")
    loss = sum(x < 0 for x in votes)
    even = votes.count(0)
    gain = 16 - loss - even
    return loss * even + loss * gain + even * gain


def forecasts():
    rows = []
    for i, w in enumerate(panels()):
        labels = [p.evaluate(w, *xy) for xy in p.GRID]
        ds = [p.mask(labels, v) for n in (1, 2) for v in neighborhood(w, 1, n)]
        if len(ds) != 450:
            raise ValueError("neighbor drift")
        rng = random.Random(2026130000 + i)
        trials = [net.group_scores(rng.sample(ds, 225))[1] for _ in range(16)]
        totals = [sum(col) for col in zip(*trials, strict=True)]
        order = list(OUT)
        random.Random(2026130100 + i).shuffle(order)
        j = max(order, key=totals.__getitem__)
        top = [t for t in OUT if totals[t] == totals[j]]
        votes = [[sample[t] for sample in trials] for t in top]
        rows.append(
            {
                "code": p.encode(w),
                "sum": totals[j],
                "point": j,
                "top": top,
                "votes": votes,
                "warn": [disagreement(v) >= 40 for v in votes],
            }
        )
    return rows


if __name__ == "__main__":
    if forecasts() != json.loads(DATA.read_text()):
        raise ValueError("prediction drift")
    print("Frozen votes matched")
