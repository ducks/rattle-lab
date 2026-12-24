"""Compile the proof, test mutations and replay the frozen architecture pilot."""

import json
from pathlib import Path

from solver.adaptive import GRID, decide, outputs
from solver.deep import evaluate, trials
from solver.exhaustion import (
    RUST,
    SHA,
    SOURCE,
    VERSION,
    checker,
    digest,
    payload,
    verdict,
    verify,
)

MUTATIONS = [
    ("while i < 343", "while i < 342", "assert(!counter(c, w))"),
    (
        "bins[pos].push(i);",
        "bins[pos].push(0);",
        "assert(bins@[s][j as int] == arm_id(w.l))",
    ),
    (
        "need - key(c, h, g, r)",
        "need + key(c, h, g, r)",
        "assert(stored(table@, pos as int, arm_id(w.l)))",
    ),
    ("while j < 289", "while j < 288", "assert(same ==> agrees(c, w))"),
    ("|| labels[k] != c.grid[c.obs[k]]", "", "labels[j] == c.grid[c.obs[j] as int]"),
    ("if !exhausted(c)", "if false", "assert(agrees(c, n))"),
    ("18 * (x + y) + 21", "18 * (x + y) + 20", "target(c, h, g, w) ==> ok"),
]


def mutants(root):
    text = SOURCE.read_text()
    for before, after, diagnostic in MUTATIONS:
        if text.count(before) != 1:
            raise ValueError(before)
        run = verify(root, text.replace(before, after).encode(), False)
        errors = run.stderr.splitlines()
        if (
            run.returncode != 1
            or diagnostic not in run.stderr
            or "1 errors" not in run.stdout
        ):
            raise ValueError(run.stdout + run.stderr)
        print(
            "rejected",
            before,
            next(s for s in errors if s.startswith("error:")),
            diagnostic,
            flush=True,
        )


def replay(binary):
    pilot = json.loads(Path("solver/structure.json").read_text())
    cases = list(trials(pilot["seed"]))[:15]
    wins = 0
    for i, ((target, base, order), row) in enumerate(
        zip(cases, pilot["trials"], strict=True)
    ):
        outcome = row["adaptive"]
        points = order[:17] + [GRID[p] for p in outcome["trace"]]
        if i != row["damage"] or len(points) != outcome["labels"]:
            raise ValueError("trace drift")
        rows = [[x, y, evaluate(target, x, y)] for x, y in points]
        if i == 0 and json.loads(
            Path("solver/exhaustion-example.json").read_text()
        ) != {"base": base, "rows": rows}:
            raise ValueError("example drift")
        chosen = decide(base, rows)
        if outcome["status"] == "repair":
            if chosen["status"] != "repair" or outputs(chosen["weights"]) != outputs(
                target
            ):
                raise ValueError("unexpected repair")
            patch = chosen["weights"]
            wins += 1
        elif outcome["status"] == "pending":
            # Test for an alternative to the planted target itself.
            patch = target
        else:
            raise ValueError("unexpected pilot outcome")
        data = payload(patch, rows)
        ok = verdict(binary, data)
        if ok != (outcome["status"] == "repair"):
            raise ValueError(f"pilot disagreement at {i}")
        print(
            "trial", i, "labels", len(rows), "exhausted", ok, digest(data), flush=True
        )
    if wins != 9:
        raise ValueError("unexpected repair count")


def controls(binary):
    for sign in (-1, 1):
        extreme = [3] * 12 + [sign * 3] * 3
        data = payload(extreme, [[8, 8, sign * 1857]])
        if not verdict(binary, data):
            raise ValueError("extreme is unique")
        for i in [0, 15, -1, -2]:
            values = data.split()
            values[i] = b"0" if values[i] != b"0" else b"1"
            if verdict(binary, b" ".join(values)):
                raise ValueError("accepted tampered input")
    print("both signed extrema accepted, eight corruptions rejected", flush=True)
    case = json.loads(Path("solver/structure-example.json").read_text())
    if verdict(binary, payload(case["base"], case["rows"])):
        raise ValueError("accepted the ambiguous corner transcript")
    print("rejected the ambiguous corner transcript", flush=True)


if __name__ == "__main__":
    with checker() as (binary, source, summary):
        print("Verus", VERSION, SHA)
        print("Rust", RUST)
        print("solver/exhaustion.rs", source)
        print(summary, flush=True)
        mutants(binary.parent)
        controls(binary)
        replay(binary)
