"""Enumerate every cheaper size-k edit against recorded rival outputs."""

import json
from itertools import combinations

from solver import plateau as p
from solver.minimum_change import DATA


def audit():
    records = {b.__name__: json.loads(path.read_text()) for b, path in p.BATCHES[1:]}
    total = 0
    for case in json.loads(DATA.read_text()):
        name, index = case["batch"], case["index"]
        final = records[name][index][-1]
        codes = final["rivals"] + [gap["code"] for gap in case["extra"]]
        target = p.decode(case["target"])
        rivals = [p.decode(code) for code in codes]
        catches = []
        for point in p.GRID:
            expected = p.evaluate(target, *point)
            catches.append(
                sum(
                    1 << i
                    for i, w in enumerate(rivals)
                    if p.evaluate(w, *point) != expected
                )
            )
        full = (1 << len(rivals)) - 1

        def hits(ids, catches=catches):
            mask = 0
            for i in ids:
                mask |= catches[i]
            return mask

        old = set(case["old"])
        outside = sorted(set(range(len(p.GRID))) - old)
        best = set(case["suite"])
        k = len(final["tests"])
        if len(best) != k or hits(best) != full or len(best - old) != case["upper"]:
            raise ValueError("invalid reported cover")
        checked = 0
        for cost in range(case["lower"]):
            for kept in combinations(sorted(old), k - cost):
                mask = hits(kept)
                for added in combinations(outside, cost):
                    if mask | hits(added) == full:
                        raise ValueError((name, index, kept, added))
                    checked += 1
        print(name, index, "cheaper suites excluded", checked)
        total += checked
    print("Total excluded", total)


if __name__ == "__main__":
    audit()
