"""Selection consumes candidate predictions and replies only."""

from collections import Counter

from ollo.forward import forward


def select(pool, grid, policy):
    if policy not in ("first", "minimax"):
        raise ValueError(policy)
    best = None
    for point in grid:
        counts = Counter(forward(w, *point) for w in pool)
        if len(counts) < 2:
            continue
        if policy == "first":
            return point
        # Break minimax ties by expected survivor count under a uniform prior.
        score = (max(counts.values()), sum(n * n for n in counts.values()), point)
        if best is None or score < best:
            best = score
    return None if best is None else best[-1]


def search(pool, grid, policy, retries):
    for _ in range(2):
        if len(pool) == 1:
            break
        if retries:
            if (yield "guess", pool[0]):
                return
            pool = pool[1:]
            if len(pool) == 1:
                break
        point = select(pool, grid, policy)
        if point is None:
            break
        label = yield "query", point
        pool = [w for w in pool if forward(w, *point) == label]
        if not pool:
            raise ValueError("inconsistent label")
    yield "guess", pool[0]
