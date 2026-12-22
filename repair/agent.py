"""Deterministic local search. Inputs contain no oracle or case identifier."""

from itertools import combinations, product

from ollo.forward import forward


def neighbors(weights, distance):
    for positions in combinations(range(len(weights)), distance):
        choices = [[v for v in range(-3, 4) if v != weights[i]] for i in positions]
        for values in product(*choices):
            new = list(weights)
            for i, v in zip(positions, values):
                new[i] = v
            yield tuple(new)


def exact(base, budget, rows):
    matches = [
        w
        for n in range(1, budget + 1)
        for w in neighbors(base, n)
        if all(forward(w, x, y) == value for x, y, value in rows)
    ]
    if len(matches) != 1:
        raise ValueError("expected a unique visible solution")
    return matches[0]


def propose(base, budget, rows, history):
    def score(w):
        errors = [abs(forward(w, x, y) - value) for x, y, value in rows]
        return sum(e != 0 for e in errors), sum(errors), w

    # Restarting from base stays possible if the previous guess was a dead end.
    pool = {
        w
        for start in (base, *history)
        for w in neighbors(start, 1)
        if w != base
        and w not in history
        and sum(a != b for a, b in zip(w, base)) <= budget
    }
    return min(pool, key=score)
