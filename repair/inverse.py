"""Solve sparse integer edits with a single free coordinate per branch."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Solution:
    prefix: tuple
    index: int
    value: int
    branches: int
    constraints: int

    @property
    def patch(self):
        return self.prefix[: self.index] + (self.value,) + self.prefix[self.index + 1 :]


def branches(base, budget):
    # Every support has one greatest index. Leave its value symbolic.
    for j in range(len(base)):
        yield base, j
    if budget == 2:
        for i in range(len(base) - 1):
            for value in range(-3, 4):
                if value != base[i]:
                    prefix = base[:i] + (value,) + base[i + 1 :]
                    for j in range(i + 1, len(base)):
                        yield prefix, j


def linear(a, b, y):
    """Preimage of a*t+b = y on [-3,3]. Empty intervals have lo > hi."""
    if not a:
        return (-3, 3) if b == y else (1, 0)
    t, rem = divmod(y - b, a)
    return (1, 0) if rem else (t, t)


def interval(weights, j, x, y, label):
    """Preimage of one observation with coordinate j free, before clipping."""
    group = 4 * (j // 4)
    residual = label
    for i in range(0, len(weights) - 1, 4):
        if i != group:
            a, b, c, d = weights[i : i + 4]
            residual -= d * max(0, a * x + b * y + c)
    if j == len(weights) - 1:
        return residual, residual
    residual -= weights[-1]
    a, b, c, d = weights[group : group + 4]
    z = a * x + b * y + c
    if j == group + 3:
        return linear(max(0, z), 0, residual)
    if not d:
        return linear(0, 0, residual)
    activation, rem = divmod(residual, d)
    if rem or activation < 0:
        return 1, 0
    slope = (x, y, 1)[j - group]
    intercept = z - weights[j] * slope
    if activation:
        return linear(slope, intercept, activation)
    # ReLU's zero region is a half-line, with inequality reversed for a negative slope.
    if slope > 0:
        return -3, (-intercept) // slope
    if slope < 0:
        return -(intercept // slope), 3
    return linear(0, max(0, intercept), 0)


def solve(base, budget, rows):
    base = tuple(base)
    rows = tuple(rows)
    if (
        len(base) not in (5, 9, 13)
        or any(type(v) is not int or abs(v) > 3 for v in base)
        or type(budget) is not int
        or budget not in (1, 2)
    ):
        raise ValueError("invalid network or budget")
    if not rows or any(
        len(row) != 3
        or any(type(v) is not int for v in row)
        or abs(row[0]) > 8
        or abs(row[1]) > 8
        for row in rows
    ):
        raise ValueError("invalid observations")
    constraints = 0
    for count, (prefix, j) in enumerate(branches(base, budget), 1):
        lo, hi = -3, 3
        for row in rows:
            constraints += 1
            left, right = interval(prefix, j, *row)
            lo, hi = max(lo, left), min(hi, right)
            if lo > hi:
                break
        if lo == base[j]:
            lo += 1
        if lo <= hi:
            return Solution(prefix, j, lo, count, constraints)
    raise ValueError("no consistent edit")
