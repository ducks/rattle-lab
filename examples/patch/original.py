"""Adapter to Ollo's signed forward function."""

import json
import runpy
from pathlib import Path

fixture = Path(__file__).resolve().parents[2] / "ollo"
forward = runpy.run_path(str(fixture / "forward.py"))["forward"]
case = json.loads((fixture / "practice.json").read_text())


def run(u, v):
    return 2 - forward(case["target"], u - 8, v - 8)
