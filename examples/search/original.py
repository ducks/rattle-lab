from bisect import bisect_left


def run(xs, key):
    i = bisect_left(xs, key)
    return i if i < len(xs) and xs[i] == key else len(xs)
