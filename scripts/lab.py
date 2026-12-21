"""Run only the trusted reference cases in this repository."""

import json
import os
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path

from binaries import check_binaries
from claims import binding, claims

ROOT = Path(__file__).resolve().parents[1]
ORDER = ["search", "ring", "network", "ledger", "capability", "patch"]


def characterize(d):
    source = runpy.run_path(str(d / "original.py"))["run"]
    cases = list(runpy.run_path(str(d / "check.py"))["cases"]())
    if not cases:
        raise ValueError("empty suite")
    for args, expected in cases:
        result = source(*args)
        if json.dumps(result) != json.dumps(expected):
            raise ValueError((args, expected, result))
    print(d.name, "source observations", len(cases), flush=True)
    return cases


def prove(d, cases, tmp):
    lib = Path(os.environ["RATTLE_ROOT"]) / "antt/lib"
    (tmp / "antt-project.json").write_text(
        json.dumps(
            {
                "name": "lab",
                "mounts": {"std": str(lib), "native": str(lib / "native")},
                "native-extensions": ["nat"],
            }
        )
    )
    (tmp / "src").mkdir()
    src = tmp / "src/Lib.antt"
    text = (d / "specs/Lib.antt").read_text() + "\n" + (d / "Property.antt").read_text()
    if d.name == "patch":
        text += binding(json.loads((ROOT / "ollo/practice.json").read_text()))
    text += claims(d.name, cases)
    src.write_text(text)
    cache = tmp / "cache"
    subprocess.run(
        ["antt", "check", "src"],
        cwd=tmp,
        check=True,
        env=dict(os.environ, ANTT_CACHE_DIR=str(cache)),
    )
    subprocess.run(
        ["antt-core", "--allow-native-ext", "nat", cache], cwd=tmp, check=True
    )
    reject(src, text + "\n" + (d / "Reject.antt").read_text(), tmp, "wrong")
    if d.name == "patch":
        # Substitute a different, still shape-compatible tuple in the claim.
        case = json.loads((ROOT / "ollo/practice.json").read_text())
        case["target"][3] = -2
        changed = (d / "specs/Lib.antt").read_text() + "\n" + binding(case)
        reject(src, changed, tmp, "afterExact")


def reject(src, text, tmp, theorem):
    src.write_text(text)
    bad = subprocess.run(
        ["antt", "check", "src"],
        cwd=tmp,
        check=False,
        capture_output=True,
        text=True,
        env=dict(os.environ, ANTT_CACHE_DIR=str(tmp / theorem)),
    )
    diagnostic = bad.stdout + bad.stderr
    if bad.returncode != 1 or f"TypeMismatch: in `{theorem}`" not in diagnostic:
        raise RuntimeError(diagnostic)
    print(
        next(line for line in diagnostic.splitlines() if "TypeMismatch:" in line),
        flush=True,
    )


if __name__ == "__main__":
    mode, *names = sys.argv[1:]
    suites = []
    for name in names or ORDER:
        if name not in ORDER:
            raise ValueError(name)
        d = ROOT / "examples" / name
        cases = characterize(d)
        with tempfile.TemporaryDirectory() as work:
            if mode == "prove":
                prove(d, cases, Path(work))
            elif mode in ("plan", "compare"):
                suites.append((d, cases))
            elif mode != "test":
                raise ValueError(mode)
    if suites:
        check_binaries(suites, mode == "plan")
