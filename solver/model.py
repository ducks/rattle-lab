"""Check the executable spec and the general interval theorem in one module."""

import hashlib
import json
from pathlib import Path

from repair.proof import check


def regression():
    """Bind the observed counterexample to the evaluator and row fold."""
    case = json.loads(Path("solver/deep.json").read_text())["regression"]

    def vector(values):
        return " ∷ ".join(map(str, values)) + " ∷ []"

    base = vector(w + 3 for w in case["base"])
    patch = vector(w + 3 for w in case["patch"])
    rows = vector(v for x, y, z in case["rows"] for v in (x + 8, y + 8, z + 38253))
    x, y, before, after = case["witness"]
    if before == after or len(case["rows"]) != 17:
        raise ValueError("expected an off-sample regression")
    return f"""
abbrev originalDeep : List ℕ
originalDeep = {base}
abbrev changedDeep : List ℕ
changedDeep = {patch}
abbrev sampleDeep : List ℕ
sampleDeep = {rows}

originalFits : fitsDeep originalDeep sampleDeep 17 ≡ true
originalFits = refl
changedFits : fitsDeep changedDeep sampleDeep 17 ≡ true
changedFits = refl
originalValue : deep originalDeep {x + 8} {y + 8} ≡ {before + 1857}
originalValue = refl
changedValue : deep changedDeep {x + 8} {y + 8} ≡ {after + 1857}
changedValue = refl
"""


def source():
    imports = {}
    bodies = []
    for file in (
        "repair/Complete.antt",
        "solver/specs/Lib.antt",
        "solver/Bridge.antt",
        "solver/Normalize.antt",
        "solver/Encoder.antt",
        "solver/Search.antt",
        "solver/Deep.antt",
        "solver/Agreement.antt",
        "solver/Adaptive.antt",
        "solver/Refusal.antt",
        "solver/Corner.antt",
        "solver/Structure.antt",
    ):
        if file == "solver/Adaptive.antt":
            bodies.append(regression())
        for line in Path(file).read_text().splitlines():
            if line.startswith("from "):
                module, names = line.split(" use ")
                imports.setdefault(module, {}).update(dict.fromkeys(names.split(", ")))
            else:
                bodies.append(line)
    lines = [f"{module} use {', '.join(names)}" for module, names in imports.items()]
    return "\n".join([*lines, *bodies, ""])


if __name__ == "__main__":
    body = source()
    print("project", hashlib.sha256(body.encode()).hexdigest())
    check(body, header="")
    print("Stream refinement passed AnTT and core replay")
