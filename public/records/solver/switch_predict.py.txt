"""Apply a fixed local-gain threshold before full-family discovery."""

import json
import random
from pathlib import Path

from solver import group_predict as group
from solver.group_predict import p

DATA = Path("solver/switch-choices.json")


def branch(gain):
    return "group" if gain > 0 else "single"


def panels():
    def key(w):
        return tuple(p.evaluate(w, *xy) for xy in p.GRID)

    seen = {key(w) for batch, _ in p.BATCHES for w in batch()}
    for previous in (group.prior.cohort(), group.panels()):
        seen.update(key(w) for w in previous)
    for seed in (2026122604, 2026122605):
        rng = random.Random(seed)
        count = 0
        while count < 24:
            w = [rng.randint(-1, 1) for _ in range(15)]
            y = key(w)
            if len(set(y)) > 1 and y not in seen:
                seen.add(y)
                yield w
                count += 1


def forecasts():
    choices = []
    for i, w in enumerate(panels(), 100):
        row = group.predict(i, w)
        row["branch"] = branch(row["group"]["peak"])
        choices.append(row)
    return choices


if __name__ == "__main__":
    if forecasts() != json.loads(DATA.read_text()):
        raise ValueError("frozen prediction drift")
    print("Both panels matched")
