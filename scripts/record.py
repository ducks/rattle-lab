"""Collect fresh checker transcripts locally. No ledger status is promoted here."""

import subprocess
import sys

from lab import ORDER, ROOT

for name in ORDER:
    command = [sys.executable, "scripts/lab.py", "prove", name]
    result = subprocess.run(
        command,
        check=False,
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    print(result.stdout, flush=True)
    result.check_returncode()
    (ROOT / "examples" / name / "artifacts/checker.log").write_text(result.stdout)
