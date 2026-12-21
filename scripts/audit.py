"""Validate recorded scopes and exercise downstream workspace creation."""

import json
import os
import subprocess
import tempfile
from pathlib import Path

from lab import ORDER, ROOT
from workspace import initialize

subprocess.run(["rewrite-in-rattle", "validate"], check=True)
pin = (Path(os.environ["TOOLKIT"]) / "guides/revision").read_text().strip()
for name in ORDER:
    directory = ROOT / "examples" / name
    ledger = directory / "artifacts/proof-manifest.json"
    report = json.loads(
        subprocess.check_output(["rewrite-in-rattle", "--json", "manifest", ledger])
    )["data"]
    if (
        report["properties"] != 2
        or report["recorded_model_proofs"] != 1
        or report["recorded_implementation_proofs"] != 1
    ):
        raise ValueError(f"{name} missing model or implementation proof")
    rows = {row["scope"]: row for row in json.loads(ledger.read_text())["properties"]}
    for scope in ["model", "implementation"]:
        row = rows[scope]
        if row["toolchain_revision"] != pin:
            raise ValueError(f"{name} toolchain mismatch")
        if row["parity"] != "passed" or row["adequacy"] != "passed":
            raise ValueError(f"{name} incomplete comparisons")
        if row["checker_result"] == "passed":
            log = (directory / row["checker_log"]).read_text()
            if scope == "model":
                if "\npassed\n" not in log or "TypeMismatch: in `wrong`" not in log:
                    raise ValueError(f"{name} incomplete model replay")
                if name == "patch" and "TypeMismatch: in `afterExact`" not in log:
                    raise ValueError("missing patch identity control")
            elif row["parity"] == "passed" and f"{name} binary matched " not in log:
                raise ValueError(f"{name} missing executable comparison")
    with tempfile.TemporaryDirectory() as tmp:
        initialize(name, Path(tmp) / "migration")
