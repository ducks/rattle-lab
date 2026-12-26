"""Replay a concrete refusal and a diagnostic-specific negative control."""

import json
from pathlib import Path

from repair.proof import check
from solver.certificate import certify_refusals, refusals

if __name__ == "__main__":
    case = json.loads(Path("solver/refusal-example.json").read_text())
    base, rows = case["base"], case["rows"]
    print("checked refusal project", certify_refusals([(base, rows)]))
    check(refusals([(base, rows[:1])]), header="", reject=True)
    print("rejected premature refusal")
