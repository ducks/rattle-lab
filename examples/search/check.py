import itertools
import random


def cases():
    rng = random.Random(410)
    for size in [0, 1, 2, 3, 7, 16, 31, 128, 1025]:
        xs = sorted(rng.randrange(256) for _ in range(size))
        for key in [0, 1, 255, 120, *xs[:2]]:
            yield [xs, key], xs.index(key) if key in xs else len(xs)
    for size in range(5):
        for xs in itertools.combinations_with_replacement(range(3), size):
            for key in range(4):
                yield [list(xs), key], xs.index(key) if key in xs else len(xs)
