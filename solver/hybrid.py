"""Bound speculative work and keep the latest complete confirmation plan."""

import signal
import time
from contextlib import contextmanager

from solver.adaptive import GRID, INDEX, decide, outputs
from solver.questions import optimize, rows
from solver.structure import alternative

SECONDS = 6
CAP = 32


class PlanningLimit(Exception):
    pass


@contextmanager
def planning_clock():
    """Temporarily borrow the main worker's timer without extending its deadline."""

    def expire(*_):
        raise PlanningLimit

    previous = signal.getsignal(signal.SIGALRM)
    remaining, interval = signal.getitimer(signal.ITIMER_REAL)
    if interval or (remaining and remaining <= SECONDS):
        raise PlanningLimit
    start = time.monotonic()
    signal.signal(signal.SIGALRM, expire)
    signal.setitimer(signal.ITIMER_REAL, SECONDS)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
        if remaining:
            signal.setitimer(
                signal.ITIMER_REAL,
                max(0.000001, remaining - (time.monotonic() - start)),
            )


def plan(grid, fixed):
    """Only simulated labels here. A partial search never certifies a plan."""
    ids = fixed.copy()
    best = None
    seeds = []
    try:
        with planning_clock():
            while query := alternative(grid, rows(grid, ids)):
                if len(ids) >= CAP:
                    return "fallback", None
                seeds.append(query["alternative"])
                ids.append(INDEX[tuple(query["input"])])
            best = ids.copy()
            for i in reversed(ids[len(fixed) :]):
                trial = [j for j in best if j != i]
                rival = alternative(grid, rows(grid, trial))
                if rival is None:
                    best = trial
                else:
                    seeds.append(rival["alternative"])
            if seeds:
                candidate, _ = optimize(grid, fixed, seeds)
                if len(candidate) < len(best):
                    best = candidate
            return "optimized", best
    except PlanningLimit:
        return ("interrupted", best) if best is not None else ("fallback", None)


def hybrid(base, ask, metrics):
    observed = []

    def query(x, y):
        observed.append([x, y, ask(x, y)])

    while (proposal := decide(base, observed))["status"] == "query":
        query(*proposal["input"])
    if "weights" not in proposal:
        return proposal
    fixed = [INDEX[x, y] for x, y, _ in observed]
    grid = outputs(proposal["weights"])
    mode, ids = plan(grid, fixed)
    metrics.update(mode=mode, opening=len(fixed))
    if ids is not None:
        for i in ids[len(fixed) :]:
            query(*GRID[i])
            if observed[-1][2] != grid[i]:
                return {"status": "inconsistent"}
    # The same full-architecture stopping rule applies even after optimization.
    while (decision := decide(base, observed, "architecture"))["status"] == "query":
        query(*decision["input"])
    return decision
