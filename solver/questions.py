"""Teaching sets and online question budgets for the first architecture pilot."""

import json
from itertools import combinations, product
from pathlib import Path

from solver.adaptive import GRID, INDEX, check_result, decide, outputs, validate_base
from solver.deep import evaluate, trials
from solver.minimum import search
from solver.structure import alternative


def rows(grid, ids):
    return [[*GRID[i], grid[i]] for i in ids]


def differences(grid, rival):
    return frozenset(i for i, z in enumerate(outputs(rival)) if z != grid[i])


def cover(conflicts, budget):
    """Branch on each possible way to contradict one remaining rival."""
    if not conflicts:
        return []
    if not budget:
        return None
    for i in sorted(conflicts[0], key=lambda i: -sum(i in s for s in conflicts)):
        rest = cover([s for s in conflicts if i not in s], budget - 1)
        if rest is not None:
            return [i, *rest]
    return None


def optimize(grid, fixed, seeds):
    rivals = {differences(grid, w): w for w in seeds}
    if any(not c or c.intersection(fixed) for c in rivals):
        raise ValueError("invalid seed")
    budget = 0
    while True:
        extra = cover(sorted(rivals, key=len), budget)
        if extra is None:
            budget += 1
            continue
        ids = fixed + extra
        query = alternative(grid, rows(grid, ids))
        if query is None:
            return ids, list(rivals.values())
        w = query["alternative"]
        diff = differences(grid, w)
        rivals = {s: v for s, v in rivals.items() if not diff <= s}
        rivals[diff] = w


def forecast(grid, fixed):
    """Simulate future answers from the tentative repair alone."""
    ids = fixed.copy()
    seeds = []
    while query := alternative(grid, rows(grid, ids)):
        seeds.append(query["alternative"])
        ids.append(INDEX[tuple(query["input"])])
    for i in reversed(ids[len(fixed) :]):
        smaller = [j for j in ids if j != i]
        query = alternative(grid, rows(grid, smaller))
        if query is None:
            ids = smaller
        else:
            seeds.append(query["alternative"])
    return optimize(grid, fixed, seeds)


def online(base, ask):
    observed = []
    while True:
        decision = decide(base, observed)
        if decision["status"] == "inconsistent":
            raise ValueError("no permitted repair")
        if decision["status"] != "query":
            break
        x, y = decision["input"]
        observed.append([x, y, ask(x, y)])
    grid = outputs(decision["weights"])
    fixed = [INDEX[x, y] for x, y, _ in observed]
    plan, rivals = forecast(grid, fixed)
    for i in plan[len(fixed) :]:
        x, y = GRID[i]
        z = ask(x, y)
        if z != grid[i]:
            raise ValueError("oracle rejected provisional repair")
        observed.append([x, y, z])
    return fixed, observed, rivals


def exclude_smaller(grid, fixed, witnesses, size):
    """Check a lower bound without calling the planner or either Rust search."""
    masks = [0] * len(GRID)
    supports = []
    for j, w in enumerate(witnesses):
        validate_base(w)
        support = [i for i, (x, y) in enumerate(GRID) if evaluate(w, x, y) != grid[i]]
        if not support or set(support).intersection(fixed):
            raise ValueError("invalid rival")
        supports.append(support)
        for i in support:
            masks[i] |= 1 << j
    # Any solution must select at least one point from each disjoint support.
    groups = []
    used = set(fixed)
    for support in sorted(supports, key=len):
        if used.isdisjoint(support):
            groups.append(support)
            used.update(support)
    free = size - 1 - len(fixed) - len(groups)
    if free < 0:
        return
    full = (1 << len(witnesses)) - 1
    for chosen in product(*groups):
        covered = 0
        for i in chosen:
            covered |= masks[i]
        # Repeated coverage patterns are interchangeable. Allow duplicates
        # by including smaller completions too.
        options = sorted({m & ~covered for m in masks} - {0})
        for k in range(min(free, len(options)) + 1):
            for extra in combinations(options, k):
                union = covered
                for m in extra:
                    union |= m
                if union == full:
                    raise ValueError("unsupported lower bound")


def replay(name, base, grid, fixed, observed, rivals):
    ids = [INDEX[x, y] for x, y, _ in observed]
    print(name, "indices", ids, "fixed", fixed, "rivals", len(rivals))
    if ids[: len(fixed)] != fixed or observed != rows(grid, ids):
        raise ValueError("trace mismatch")
    exclude_smaller(grid, fixed, rivals, len(ids))
    try:
        exclude_smaller(grid, fixed, rivals, len(ids) + 1)
    except ValueError as e:
        if str(e) != "unsupported lower bound":
            raise
    else:
        raise ValueError("accepted false lower bound")
    print("Lower bound passed, rejected inflated minimum")
    result = decide(base, observed, "architecture")
    if result["status"] != "repair" or outputs(result["weights"]) != grid:
        raise ValueError("wrong repair")
    checked = check_result(base, observed, "architecture", result)
    print(json.dumps(checked))
    Path(f"target/questions-{name}.json").write_text(
        json.dumps({"base": base, "rows": observed})
    )
    Path(f"target/rivals-{name}.json").write_text(json.dumps(rivals))


def main():
    target, base, _ = next(trials(418))
    calls = []

    def ask(x, y):
        calls.append((x, y))
        return evaluate(target, x, y)

    fixed, observed, rivals = online(base, ask)
    if calls != [(x, y) for x, y, _ in observed]:
        raise ValueError("unaccounted oracle call")
    grid = outputs(target)
    replay("online", base, grid, fixed, observed, rivals)
    case = json.loads(Path("solver/exhaustion-example.json").read_text())
    if base != case["base"] or any(
        evaluate(target, x, y) != z for x, y, z in case["rows"]
    ):
        raise ValueError("wrong pilot")
    _, seeds = search(target, case["rows"])
    ids, rivals = optimize(grid, [], seeds)
    replay("global", base, grid, [], rows(grid, ids), rivals)
    if (len(observed), len(ids)) != (10, 9):
        raise ValueError("pilot results changed")


if __name__ == "__main__":
    main()
