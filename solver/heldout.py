"""Replay a mixed-sign repair on the 272 points omitted from the request."""

import hashlib
import json
import random
import tempfile
from pathlib import Path

from ollo.forward import forward
from solver.compare import native
from solver.run import BINARY
from solver.scale import GRID


def fixture():
    rng = random.Random(410)
    target = [rng.randint(-3, 3) for _ in range(1001)]
    base = target.copy()
    base[817] = base[995] = 0
    rows = [[x, y, forward(target, x, y)] for x, y in rng.sample(GRID, 17)]
    return target, {"base": base, "edits": 2, "rows": rows}


def assess(target, request, answer):
    base = request["base"]
    patch = answer["patch"]
    changed = [i for i, (a, b) in enumerate(zip(base, patch, strict=True)) if a != b]
    if not 1 <= len(changed) <= request["edits"] or any(
        type(w) is not int or abs(w) > 3 for w in patch
    ):
        raise ValueError("invalid patch")
    rows = request["rows"]
    if answer != {
        "status": "fits_observations",
        "observations": len(rows),
        "changed": changed,
        "patch": patch,
    } or any(forward(patch, x, y) != z for x, y, z in rows):
        raise ValueError("failed supplied observations")
    unseen = set(GRID) - {(x, y) for x, y, _ in rows}

    def errors(weights):
        return sum(forward(weights, *p) != forward(target, *p) for p in unseen)

    return {
        "observations": len(rows),
        "held_out": len(unseen),
        "errors_before": errors(base),
        "errors_after": errors(patch),
        "edits": [[i, patch[i]] for i in changed],
        "exact_recovery": patch == target,
    }


if __name__ == "__main__":
    target, request = fixture()
    payload = json.dumps(request)
    Path("target/heldout-request.json").write_text(payload)
    with tempfile.TemporaryDirectory() as tmp:
        answer = native(BINARY.resolve(), Path(tmp) / "request", payload)
    report = assess(target, request, answer)
    report["binary_sha256"] = hashlib.sha256(BINARY.read_bytes()).hexdigest()
    print(json.dumps(report, indent=2))
