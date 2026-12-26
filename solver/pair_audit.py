"""Post-hoc tie sensitivity, direct suite checks and one concrete pair."""

import hashlib
import json
import subprocess
from pathlib import Path
from statistics import mean

from repair.proof import check
from solver.pair_counterexample import audit
from solver.pair_predict import CHOICES, OLD, OUT, neighborhood, p, scores, simplest
from solver.pair_score import DATA, plan, unpack


def ties(c, r):
    w = p.decode(c["code"])
    labels = [p.evaluate(w, *xy) for xy in p.GRID]
    ds = simplest([p.mask(labels, u) for n in (1, 2) for u in neighborhood(w, 1, n)])
    single, pair = scores([d for d in ds if d & OLD])
    row = []
    for pred in [pair, single, [0] * 49 + r["counts"]]:
        peak = max(pred)
        top = [i for i in OUT if pred[i] == peak]
        row.extend(
            [
                mean(r["counts"][i - 49] / r["peak"] for i in top),
                mean(i in r["savings"] for i in top),
                int(any(i in r["savings"] for i in top)),
                int(all(i in r["savings"] for i in top)),
            ]
        )
    return row


def replay(c, r, line):
    ds = [unpack(x) for x in json.loads(line)[0]]
    for j in sorted(
        {c[key]["point"] for key in ("pair", "single")} & set(r["savings"])
    ):
        active = simplest([d & OLD for d in ds if not d >> j & 1])
        used = []
        while True:
            kept = plan(used)
            mask = sum(1 << i for i in kept)
            missing = next((d for d in active if not d & mask), None)
            if missing is None:
                break
            used.append(missing)
        if len(kept) + 1 >= r["old_min"]:
            raise ValueError("no saving")
        yield " ".join(map(str, [c["code"], j, *kept]))


def example(c, r):
    j = c["pair"]["point"]
    code = c["code"]
    target = p.decode(code)
    labels = [p.evaluate(target, *xy) for xy in p.GRID]
    raw = subprocess.check_output([p.SEARCH, "discover"], input=str(code), text=True)
    conflicts = {p.mask(labels, v): v for v in json.loads(raw)[-1]}
    hit = [d for d in conflicts if d & OLD and d >> j & 1]
    pairs = [(a, b) for i, a in enumerate(hit) for b in hit[:i] if not a & b & OLD]
    if len(pairs) != r["counts"][j - 49]:
        raise ValueError("pair count mismatch")
    a, b = pairs[0]
    x, y = p.GRID[j]
    nets = [target, conflicts[a], conflicts[b]]
    print(
        "Forecast",
        (x, y),
        "codes",
        [p.encode(v) for v in nets],
        "answers",
        [p.evaluate(v, x, y) for v in nets],
    )
    parts = [
        "from native.Bool use all_below",
        Path("solver/specs/Lib.antt").read_text(),
    ]
    for i, v in enumerate(nets):
        weights = p.vector(n + 3 for n in v)
        parts.append(f"""abbrev net{i} : List ℕ
net{i} = {weights}
answer{i} : deep net{i} {x + 8} {y + 8} ≡ {p.evaluate(v, x, y) + 1857}
answer{i} = refl""")
    parts.append(f"""abbrev wrong : List ℕ → ℕ → ℕ → ℕ
wrong v x y = cond (eqb (deep net0 x y) (deep v x y)) 0 1
abbrev errors : ℕ → ℕ → ℕ
errors x y = wrong net1 x y + wrong net2 x y
separate : all_below 7 (λ x. all_below 7 (λ y. leb (errors (x + 5) (y + 5)) 1)) ≡ true
separate = refl
result0 : errors {x + 8} {y + 8} ≡ 2
result0 = refl""")
    body = "\n".join(parts) + "\n"
    check(body, header="")
    check(body.replace("≡ 2\nresult0", "≡ 1\nresult0"), header="", reject=True)
    print(
        "AnTT and core checked separate errors and shared hit",
        hashlib.sha256(body.encode()).hexdigest(),
    )
    print("Rejected single hit")


if __name__ == "__main__":
    choices = json.loads(CHOICES.read_text())
    rows = json.loads(DATA.read_text())
    stats = [ties(c, r) for c, r in zip(choices, rows, strict=True)]
    print(
        "Tie averages (pair, single, oracle): mean fraction, expected savings successes, any, all"
    )
    print(
        [
            round(sum(col) / (len(rows) if i % 4 == 0 else 1), 4)
            for i, col in enumerate(zip(*stats))
        ],
        flush=True,
    )
    lines = subprocess.check_output(
        ["target/pair-layers"],
        input=" ".join(str(c["code"]) for c in choices),
        text=True,
    ).splitlines()
    checks = [
        s
        for c, r, line in zip(choices, rows, lines, strict=True)
        for s in replay(c, r, line)
    ]
    print("Suite replays: target, outside ID, retained grid IDs", flush=True)
    print("\n".join(checks), flush=True)
    out = subprocess.check_output(
        ["target/pair-layers", "replay"], input="\n".join(checks), text=True
    )
    if not checks or out.splitlines() != ["ok"] * len(checks):
        raise ValueError("missing exhaustive replay")
    print("All distinct successful guesses passed direct enumeration", flush=True)
    example(choices[7], rows[7])
    audit(choices, rows, lines)
