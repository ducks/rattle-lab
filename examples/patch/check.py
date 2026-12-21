import json
import runpy
from itertools import product
from pathlib import Path


def cases():
    fixture = Path(__file__).resolve().parents[2] / "ollo"
    forward = runpy.run_path(str(fixture / "forward.py"))["forward"]
    case = json.loads((fixture / "practice.json").read_text())
    base, target = case["base"], case["target"]
    if (
        case["id"] != "w1-e1-000"
        or case["width"] != 1
        or case["edits"] != 1
        or len(base) != 5
        or len(target) != 5
        or any(type(w) is not int or abs(w) > 3 for w in base + target)
        or sum(a != b for a, b in zip(base, target)) != 1
    ):
        raise ValueError("invalid patch")
    for x, y, old, new in case["visible"]:
        if (forward(base, x, y), forward(target, x, y)) != (old, new):
            raise ValueError("visible observations changed")
    preserved = repaired = 0
    for x, y in product(range(-8, 9), repeat=2):
        old = 2 - forward(base, x, y)
        desired = 0 if y <= x else 6 * (y - x) - 3
        if (old == desired) != (y <= x):
            raise ValueError("incorrect unaffected region")
        preserved += old == desired
        repaired += old != desired
        yield [x + 8, y + 8], desired
    print("unchanged", preserved, "repaired", repaired, flush=True)
