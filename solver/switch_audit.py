"""Post-hoc panel A, index 11. Check lower bounds before and after one question."""

import hashlib
import json
import subprocess
from pathlib import Path

from repair.proof import check
from solver.switch_predict import DATA, p
from solver.switch_score import RESULTS

TARGET = 1106112
# One rival for each perimeter point, in GRID order.
RIM = (
    3289062,
    3288570,
    3576426,
    3289194,
    3576258,
    3288726,
    24147,
    3576396,
    3615210,
    3288594,
    3288756,
    3289140,
    3331038,
    3576312,
    3615294,
    3288672,
    3288678,
    24093,
    3615156,
    3288754,
    3331036,
    3615184,
    3615324,
    3330960,
)
# Six rivals agreeing at (-3,7), with disjoint old error sets.
LEFT = (1431656, 1431516, 1064586, 1064914, 1283745, 1438891)


def model(suite):
    def weights(code):
        return p.vector(v + 3 for v in p.decode(code))

    parts = [
        "from native.Bool use all_below",
        Path("solver/specs/Lib.antt").read_text(),
        f"""abbrev wanted : List ℕ
wanted = {weights(TARGET)}
oldAnswers : all_below 7 (λ x. all_below 7 (λ y. eqb (deep wanted (x + 5) (y + 5)) 1856)) ≡ true
oldAnswers = refl
outsideAnswer : deep wanted 5 15 ≡ 1857
outsideAnswer = refl""",
    ]
    for i, code in enumerate(RIM):
        x, y = p.GRID[25 + i]
        parts.append(f"""rim{i} : all_below 7 (λ x. all_below 7 (λ y.
  eqb (cond (eqb (deep ({weights(code)}) (x + 5) (y + 5)) 1856) 0 1)
      (cond (eqb x {x + 3} && eqb y {y + 3}) 1 0))) ≡ true
rim{i} = refl""")
    for i, code in enumerate(LEFT):
        w = p.decode(code)
        (hit,) = [j for j in suite[1:] if p.evaluate(w, *p.GRID[j]) != -1]
        x, y = p.GRID[hit]
        parts.append(f"""abbrev rival{i} : List ℕ
rival{i} = {weights(code)}
same{i} : deep rival{i} 5 15 ≡ 1857
same{i} = refl
abbrev diff{i} : ℕ → ℕ → ℕ
diff{i} x y = cond (eqb (deep rival{i} x y) 1856) 0 1
hit{i} : diff{i} {x + 8} {y + 8} ≡ 1
hit{i} = refl""")
    total = " + ".join(f"diff{i} (x + 5) (y + 5)" for i in range(len(LEFT)))
    parts.append(f"""result0 : all_below 7 (λ x. all_below 7 (λ y.
  leb ({total}) 1)) ≡ true
result0 = refl""")
    return "\n".join(parts) + "\n"


def audit():
    c = json.loads(DATA.read_text())[11]
    r = json.loads(RESULTS.read_text())[11]
    j = c["group"]["point"]
    (suite,) = [s for s in r["suites"] if s[0] == j]
    if (
        c["code"] != TARGET
        or r["code"] != TARGET
        or c["branch"] != "group"
        or p.GRID[j] != (-3, 7)
        or r["minimum"] != len(RIM)
        or len(RIM) != 24
        or len(LEFT) != 6
        or len(suite) != 7
        or any(i >= 49 for i in suite[1:])
    ):
        raise ValueError("unexpected example")
    # Exercise the existing nested-domain verifier with trivial full
    # suites on the other squares and only the perimeter on 7x7.
    request = [TARGET]
    for side in p.SIDES:
        ids = range(25, 49) if side == 7 else range(side**2)
        request.extend([len(ids), *ids])
    result = subprocess.check_output(
        [p.SEARCH, "verify"], input=" ".join(map(str, request)), text=True
    )
    if result.strip() != f"{TARGET} ok":
        raise ValueError("old suite replay failed")
    print(
        "Old perimeter sufficient. Replacement checked by switch_score:",
        [p.GRID[i] for i in suite],
        flush=True,
    )
    body = model(suite)
    check(body, header="")
    print(
        "AnTT and core checked 24 singleton errors and six disjoint surviving rivals",
        hashlib.sha256(body.encode()).hexdigest(),
        flush=True,
    )
    # Require zero mistakes at every old input, contradicting the hits.
    check(
        body.replace(") 1)) ≡ true\nresult0", ") 0)) ≡ true\nresult0"),
        header="",
        reject=True,
    )
    print("Rejected zero residual errors")


if __name__ == "__main__":
    audit()
