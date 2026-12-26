"""Same damaged parameters and damage location, different question budgets."""

import hashlib
from pathlib import Path

from repair.proof import check
from solver.certificate import vector
from solver.difficulty_report import paired_example
from solver.spikes import audit, witnesses


def constant_claim(weights):
    spec = Path("solver/specs/Lib.antt").read_text()
    return f"""from native.Bool use all_below
{spec}
abbrev original : List ℕ
original = {vector(k + 3 for k in weights)}
result0 : all_below 17 (λ x. all_below 17 (λ y. eqb (deep original x y) 1856)) ≡ true
result0 = refl
"""


def main():
    other = paired_example()
    audit(-1, witnesses(-1))
    body = constant_claim(other)
    check(body, header="")
    print(
        "Case 82, coefficient 7 restored to -2, all 289 outputs equal -1. AnTT and core passed",
        hashlib.sha256(body.encode()).hexdigest(),
        flush=True,
    )
    other[7] = 2
    check(constant_claim(other), header="", reject=True)
    print("Rejected same constant claim for coefficient 7 restored to 2")


if __name__ == "__main__":
    main()
