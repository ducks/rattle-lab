"""Synthesize a one-label decoder for the known hidden-bias fault in the public task."""

from repair.proof import check
from repair.run import GRID


def anchor():
    # The original unit is [-2,2,b,-3] with output offset 2.
    # Require activity even at b=-3. On that region the slope is -3.
    for x, y in GRID:
        minimum = 2 * (y - x) - 3
        if minimum > 0:
            return x + 8, y + 8, 464 - 3 * minimum
    raise ValueError("no uniformly active input")


def certificate():
    u, v, intercept = anchor()
    return f"""from Prim.Native.Nat use ℕ, ◌+◌, ◌-◌, ◌*◌, ◌/◌, ◌≤◌
from std.Path use ap, refl, ◌≡◌

-- Inputs shifted by 8, output by 462, bias k by 3.
abbrev unit : ℕ → ℕ → ℕ → ℕ
unit k u v = 464 - 3 * ((2 * v + k) - (2 * u + 3))

abbrev infer : (ℕ → ℕ → ℕ) → ℕ
infer f = ({intercept} - f {u} {v}) / 3

abbrev repair : (ℕ → ℕ → ℕ) → ℕ → ℕ → ℕ
repair f = unit (infer f)

recover : (k : ℕ) → k ≤ 6 → infer (unit k) ≡ k
recover k h = omega

policy : (k : ℕ) → k ≤ 6 → repair (unit k) ≡ unit k
policy k h = ap unit (recover k h)

-- Behavioral contract from the public patch task, independent of target weights.
abbrev contract : ℕ → ℕ → ℕ
contract u v = 464 - ((6 * (v - u)) - 3)

legal : (1 ≤ infer contract) × (infer contract ≤ 6)
legal = (omega, omega)

realizes : (u v : ℕ) → repair contract u v ≡ contract u v
realizes u v = omega
"""


def replay():
    body = certificate()
    check(body, header="")
    # The original bias cannot realize the required drop at the chosen input.
    u, v, _ = anchor()
    check(
        body + f"result0 : unit 0 {u} {v} ≡ contract {u} {v}\nresult0 = refl\n",
        header="",
        reject=True,
    )


if __name__ == "__main__":
    replay()
