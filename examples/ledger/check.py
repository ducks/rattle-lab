from itertools import product


def cases():
    limit = (1 << 32) - 1
    for a, b, amount in product((0, 1, 7, limit - 1, limit), repeat=3):
        moved = amount if amount <= min(a, limit - b) else 0
        for field, expected in enumerate((a - moved, b + moved, int(moved == amount))):
            yield [a, b, amount, field], expected
