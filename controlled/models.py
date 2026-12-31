"""Closed, fixed-vector AnTT checks. The search itself is outside these terms."""

import hashlib
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

from controlled.engine import require
from repair.proof import HEADER, expression
from solver.certificate import vector


def source(c, rows, attempts, selected):
    deep = c["layout"] == "deep"
    body = [Path("solver/specs/Lib.antt").read_text() if deep else HEADER]
    if c["id"] == "CP-005":
        claims = []
        for a in attempts:
            x, y, _, want, _, actual, _ = a["counterexample"]
            require(actual != want, "missing refutation")
            claims.append((a["vector"], x, y, want, False))
    else:
        claims = [
            (selected, x, y, want, True) for x, y, _, want, g in rows if g != "heldout"
        ]
    vectors = []
    for i, (w, x, y, want, ok) in enumerate(claims):
        if w not in vectors:
            vectors.append(w)
            j = len(vectors)
            if deep:
                term = f"deep ({vector(v + 3 for v in w)}) u v"
            else:
                term = expression(w)
            body.append(f"abbrev net{j} : ℕ → ℕ → ℕ\nnet{j} u v = {term}")
        expected = (2 - want if c["oracle"] == "gap" else want) + (
            1857 if deep else 462
        )
        result = "true" if ok else "false"
        body.append(
            f"result{i} : eqb (net{vectors.index(w) + 1} {x + 8} {y + 8}) {expected} ≡ {result}\nresult{i} = refl"
        )
    return "\n".join(body) + "\n", len(claims)


def verify(text):
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp)
        lib = Path(os.environ["RATTLE_ROOT"]) / "antt/lib"
        (path / "antt-project.json").write_text(
            json.dumps(
                {
                    "name": "controlled",
                    "mounts": {"std": str(lib), "native": str(lib / "native")},
                    "native-extensions": ["nat"],
                }
            )
        )
        (path / "src").mkdir()
        term = path / "src/Lib.antt"
        checks = []
        for mode in ("positive", "core", "wrong"):
            cache = "wrong-cache" if mode == "wrong" else "cache"
            if mode == "positive":
                term.write_text(text)
            if mode == "wrong":
                wrong = "false" if "≡ true\nresult0" in text else "true"
                prefix, tail = text.split("\nresult0 = refl", 1)
                term.write_text(
                    prefix.rsplit("≡", 1)[0] + f"≡ {wrong}\nresult0 = refl" + tail
                )
            args = (
                ["antt-core", "--allow-native-ext", "nat", cache]
                if mode == "core"
                else ["antt", "check", "src"]
            )
            start = time.monotonic()
            proc = subprocess.run(
                args,
                cwd=path,
                env=dict(os.environ, ANTT_CACHE_DIR=str(path / cache)),
                capture_output=True,
                timeout=180,
                check=False,
            )
            log = (proc.stdout + proc.stderr).decode(errors="replace")
            if mode == "wrong":
                require(
                    proc.returncode == 1 and "TypeMismatch: in `result0`" in log,
                    "wrong equality was not specifically rejected",
                )
            elif proc.returncode:
                raise RuntimeError(log[:1200])
            checks.append(
                {
                    "case": mode,
                    "command": args,
                    "exit": proc.returncode,
                    "seconds": round(time.monotonic() - start, 3),
                    "stdout": hashlib.sha256(proc.stdout).hexdigest(),
                    "stderr": hashlib.sha256(proc.stderr).hexdigest(),
                }
            )
        return checks
