"""Generate a closed AnTT claim for one resolved adaptive transcript."""

import hashlib
import json
from pathlib import Path

from repair.proof import check
from solver.adaptive import decide, validate_base, validate_rows


def vector(values):
    return " ∷ ".join(map(str, values)) + " ∷ []"


def claim(base, rows, patch):
    validate_base(base)
    validate_rows(rows)
    validate_base(patch)
    # Encode a legal single write, including identity as a special case.
    changes = [i for i in range(15) if patch[i] != base[i]]
    if len(changes) > 1:
        raise ValueError("over budget")
    j = changes[0] if changes else 0
    weights = vector(w + 3 for w in base)
    observations = vector(v for x, y, z in rows for v in (x + 8, y + 8, z + 38253))
    spec = Path("solver/specs/Lib.antt").read_text()
    agreement = Path("solver/Agreement.antt").read_text()
    imports, body = agreement.split("\n", 1)
    return f"""{imports}
{spec}
{body}
abbrev initialWeights : List ℕ
initialWeights = {weights}
abbrev observedRows : List ℕ
observedRows = {observations}
result0 : consistentGrid initialWeights (set initialWeights {j} {patch[j] + 3}) observedRows {len(rows)} ≡ true
result0 = refl
"""


def refusals(cases):
    if not cases:
        raise ValueError("empty refusal batch")
    body = [
        "from native.Bool use all_below",
        Path("solver/specs/Lib.antt").read_text(),
        Path("solver/Refusal.antt").read_text(),
    ]
    for i, (base, rows) in enumerate(cases):
        validate_base(base)
        validate_rows(rows)
        weights = vector(w + 3 for w in base)
        observations = vector(v for x, y, z in rows for v in (x + 8, y + 8, z + 38253))
        body.append(f"""result{i} : noSingle ({weights}) ({observations}) {len(rows)} ≡ true
result{i} = refl""")
    return "\n".join(body) + "\n"


def certify_refusals(cases):
    project = refusals(cases)
    check(project, header="")
    return hashlib.sha256(project.encode()).hexdigest()


def certify(base, rows, patch):
    project = claim(base, rows, patch)
    check(project, header="")
    return hashlib.sha256(project.encode()).hexdigest()


if __name__ == "__main__":
    case = json.loads(Path("solver/adaptive-example.json").read_text())
    base, rows = case["base"], case["rows"]
    patch = decide(base, rows)["weights"]
    print("checked adaptive project", certify(base, rows, patch))
    check(claim(base, rows[:-1], patch), header="", reject=True)
    print("rejected premature decision")
    check(claim(base, rows, base), header="", reject=True)
    print("rejected inconsistent no-op")
