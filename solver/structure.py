"""Ask for a counterexample against arbitrary weights in the fixed architecture."""

import json
import subprocess
from pathlib import Path

from solver.deep import evaluate
from solver.scale import GRID

SEARCH = Path("target/structure")


def alternative(expected, rows):
    if not rows or any(expected[GRID.index((x, y))] != z for x, y, z in rows):
        raise ValueError("expected a provisional fit")
    indices = [GRID.index((x, y)) for x, y, _ in rows]
    payload = " ".join(map(str, (*expected, *indices)))
    run = subprocess.run(
        [SEARCH], input=payload, text=True, capture_output=True, timeout=30, check=True
    )
    if run.stderr:
        raise ValueError("unexpected search diagnostics")
    if run.stdout == "null\n":
        return None
    witness = json.loads(run.stdout)
    if (
        not isinstance(witness, list)
        or len(witness) != 15
        or any(type(w) is not int or abs(w) > 3 for w in witness)
    ):
        raise ValueError("invalid counterexample")
    actual = [evaluate(witness, *xy) for xy in GRID]
    if any(actual[i] != expected[i] for i in indices):
        raise ValueError("counterexample fails supplied observations")
    i = max(range(len(GRID)), key=lambda j: abs(actual[j] - expected[j]))
    if actual[i] == expected[i]:
        raise ValueError("counterexample agrees everywhere")
    return {
        "status": "query",
        "input": list(GRID[i]),
        "challenge": "architecture",
        "alternative": witness,
        "predictions": [expected[i], actual[i]],
    }


def pair_claim(rows, result):
    from solver.adaptive import validate_base, validate_rows
    from solver.certificate import vector

    validate_rows(rows)
    first, other = result["provisional"], result["alternative"]
    validate_base(first)
    validate_base(other)
    x, y = result["input"]
    if (x, y) not in GRID:
        raise ValueError("question outside grid")
    observations = vector(v for a, b, z in rows for v in (a + 8, b + 8, z + 38253))
    spec = Path("solver/specs/Lib.antt").read_text()
    return f"""{spec}
abbrev possibleA : List ℕ
possibleA = {vector(w + 3 for w in first)}
abbrev possibleB : List ℕ
possibleB = {vector(w + 3 for w in other)}
abbrev sample : List ℕ
sample = {observations}
result0 : (fitsDeep possibleA sample {len(rows)} && fitsDeep possibleB sample {len(rows)} &&
  cond (eqb (deep possibleA {x + 8} {y + 8}) (deep possibleB {x + 8} {y + 8})) false true) ≡ true
result0 = refl
"""


def certify_pair(rows, result):
    import hashlib

    from repair.proof import check

    body = pair_claim(rows, result)
    check(body, header="")
    return hashlib.sha256(body.encode()).hexdigest()


if __name__ == "__main__":
    from repair.proof import check
    from solver.adaptive import decide

    req = json.loads(Path("solver/structure-example.json").read_text())
    rows = req["rows"]
    result = decide(req["base"], rows, "architecture")
    print("checked competing networks", certify_pair(rows, result))
    false = {**result, "input": rows[0][:2]}
    check(pair_claim(rows, false), header="", reject=True)
    print("rejected a question on which the networks agree")
