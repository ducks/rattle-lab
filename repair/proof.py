"""Generate closed AnTT checks for one integer ReLU proposal at a time."""

import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

HEADER = """from Prim.Native.Nat use ℕ, ◌+◌, ◌-◌, ◌*◌
from native.Bool use eqb, all_below
from std.Bool use true, false, cond
from std.Path use refl, ◌≡◌

abbrev delta : ℕ → ℕ → ℕ
delta a b = cond (eqb a b) 0 1
"""


def expression(weights):
    # Separate positive and negative summands before truncated subtraction.
    plus, minus = [str(462 + weights[-1])], ["0"]
    for i in range(0, len(weights) - 1, 4):
        a, b, c, d = weights[i : i + 4]
        k = c - 8 * (a + b)
        pos, neg = [str(max(k, 0))], [str(max(-k, 0))]
        for w, x in [(a, "u"), (b, "v")]:
            (pos if w >= 0 else neg).append(f"{abs(w)} * {x}")
        unit = f"({' + '.join(pos)} - ({' + '.join(neg)}))"
        (plus if d >= 0 else minus).append(f"{abs(d)} * {unit}")
    return f"{' + '.join(plus)} - ({' + '.join(minus)})"


def reference(weights):
    # Keep the oracle in signed-pair form. Cancel the input shift per term.
    # Start each unit with 153 of credit so even three negative units fit.
    terms = [str(3 + weights[-1] + 153 * (3 - (len(weights) - 1) // 4))]
    for i in range(0, len(weights) - 1, 4):
        a, b, c, d = weights[i : i + 4]
        pos, neg = [str(max(c, 0))], [str(max(-c, 0))]
        for w, x in [(a, "u"), (b, "v")]:
            p, n = (pos, neg) if w >= 0 else (neg, pos)
            p.append(f"{x} * {abs(w)}")
            n.append(f"8 * {abs(w)}")
        op = "+" if d >= 0 else "-"
        terms.append(f"(153 {op} ({' + '.join(pos)} - ({' + '.join(neg)})) * {abs(d)})")
    return " + ".join(terms)


def claim(i, case, patch, witness):
    base = case["base"]
    if len(patch) != len(base) or any(type(x) is not int or abs(x) > 3 for x in patch):
        raise ValueError("invalid shape or parameter")
    distance = sum(a != b for a, b in zip(base, patch))
    if not 1 <= distance <= case["edits"]:
        raise ValueError("invalid edit count")
    edits = " + ".join(f"delta {a + 3} {b + 3}" for a, b in zip(base, patch))
    text = f"""
budget{i} : {edits} ≡ {distance}
budget{i} = refl
abbrev found{i} : ℕ → ℕ → ℕ
found{i} u v = {expression(patch)}
abbrev goal{i} : ℕ → ℕ → ℕ
goal{i} u v = {reference(case["target"])}
"""
    if witness is None:
        prop = f"all_below 17 (λ u. all_below 17 (λ v. eqb (found{i} u v) (goal{i} u v))) ≡ true"
    else:
        x, y, actual, expected = witness
        args = f"{x + 8} {y + 8}"
        text += f"""got{i} : found{i} {args} ≡ {actual + 462}
got{i} = refl
want{i} : goal{i} {args} ≡ {expected + 462}
want{i} = refl
"""
        prop = f"eqb (found{i} {args}) (goal{i} {args}) ≡ false"
    return text + f"result{i} : {prop}\nresult{i} = refl\n"


def check(body, *, reject=False, header=HEADER):
    start = time.monotonic()
    lib = Path(os.environ["RATTLE_ROOT"]) / "antt/lib"
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "antt-project.json").write_text(
            json.dumps(
                {
                    "name": "feedback",
                    "mounts": {"std": str(lib), "native": str(lib / "native")},
                    "native-extensions": ["nat"],
                }
            )
        )
        (root / "src").mkdir()
        (root / "src/Lib.antt").write_text(header + body)
        cache = root / "cache"
        run = subprocess.run(
            ["antt", "check", "src"],
            check=False,
            cwd=root,
            env=dict(os.environ, ANTT_CACHE_DIR=str(cache)),
            capture_output=True,
            text=True,
        )
        if reject:
            if (
                run.returncode != 1
                or "TypeMismatch: in `result0`" not in run.stdout + run.stderr
            ):
                raise RuntimeError("missing expected result0 rejection")
        elif run.returncode:
            raise RuntimeError((run.stdout + run.stderr)[:1500])
        else:
            subprocess.run(
                ["antt-core", "--allow-native-ext", "nat", cache],
                cwd=root,
                check=True,
                stdout=subprocess.DEVNULL,
            )
    return round(time.monotonic() - start, 3)
