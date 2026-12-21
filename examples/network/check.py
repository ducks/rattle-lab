from itertools import product


def cases():
    for u, v in product(range(17), repeat=2):
        gap = v - u
        yield [u, v], 0 if gap < 2 else 6 * gap - 9
