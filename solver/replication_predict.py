"""Fresh targets for a direct replication of the frozen tie-breaker."""

import json
import random
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from solver import tiebreak_predict as original
from solver.tiebreak_predict import net, p, prior

DATA = Path("solver/replication-choices.json")
SIZE = 96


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
    ):
        seen.update(key(w) for w in cohort())
    for seed in (2026122616, 2026122617):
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
    k, offset = divmod(i, SIZE)
    return 1000 * (k + 1) + offset


def forecasts():
    with ProcessPoolExecutor(6) as pool:
        return list(pool.map(original.predict, map(index, range(2 * SIZE)), panels()))


if __name__ == "__main__":
    if forecasts() != json.loads(DATA.read_text()):
        raise ValueError("replication forecast drift")
    print("Both panels reproduced the frozen choices")
