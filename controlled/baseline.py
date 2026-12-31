"""Re-run the original trusted patch harness without changing its inputs."""

import hashlib
import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

COMPILER = "f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0"
ROOT = Path("target/controlled")


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def tools():
    return {
        name: digest(Path(shutil.which(name)))
        for name in ("antt", "antt-core", "python3")
    }


def inputs():
    paths = [
        Path(p)
        for p in (
            "ollo/practice.json",
            "ollo/forward.py",
            "repair/revision",
            "flake.lock",
            "scripts/lab.py",
            "scripts/claims.py",
            "scripts/binaries.py",
            "controlled/baseline.py",
        )
    ]
    paths.extend(
        p
        for p in Path("examples/patch").rglob("*")
        if p.is_file() and "__pycache__" not in p.parts
    )
    return {str(p): digest(p) for p in sorted(paths)}


def run():
    ROOT.mkdir(parents=True, exist_ok=True)
    revision = Path("repair/revision").read_text().strip()
    if (
        Path(os.environ["TOOLKIT"]) / "guides/revision"
    ).read_text().strip() != revision:
        raise ValueError("revision mismatch")
    report = {"revision": revision, "inputs": inputs(), "tools": tools(), "checks": {}}
    dest = ROOT / "baseline.json"
    dest.write_text(json.dumps(report, indent=2) + "\n")
    for mode, cap in (("test", 30), ("prove", 180), ("compare", 1800)):
        command = ["python3", "scripts/lab.py", mode, "patch"]
        record = {"command": command, "timeout_s": cap}
        report["checks"][mode] = record
        if mode == "compare":
            root = os.environ.get("BOOTSTRAPPED_ROOT")
            compiler = Path(root or ".") / "rattle/build/rattle"
            if not root or not compiler.is_file():
                record.update(
                    status="BLOCKED", reason="missing BOOTSTRAPPED_ROOT compiler"
                )
                dest.write_text(json.dumps(report, indent=2) + "\n")
                break
            if digest(compiler) != COMPILER:
                raise ValueError("compiler identity mismatch")
            record["compiler"] = COMPILER
        start = time.monotonic()
        log = ROOT / (mode + ".log")
        with log.open("wb") as f:
            try:
                ret = subprocess.run(
                    command,
                    stdout=f,
                    stderr=subprocess.STDOUT,
                    timeout=cap,
                    check=False,
                ).returncode
            except subprocess.TimeoutExpired:
                ret = None
        out = log.read_text(errors="replace")
        record.update(
            seconds=round(time.monotonic() - start, 3),
            exit=ret,
            log_sha256=digest(log),
            status="PASS" if ret == 0 else "FAILED",
        )
        if mode == "compare" and ret == 0:
            record["binary"] = re.search(
                r"patch binary matched 289 sha256 ([0-9a-f]{64})", out
            )[1]
        if mode == "prove" and ret == 0:
            if not all(
                f"TypeMismatch: in `{name}`" in out for name in ("wrong", "afterExact")
            ):
                raise ValueError("missing model rejection")
            record["rejected"] = ["wrong", "afterExact"]
        if report["inputs"] != inputs():
            raise ValueError("baseline changed during replay")
        dest.write_text(json.dumps(report, indent=2) + "\n")
        print(mode, record, flush=True)
        if ret != 0:
            raise SystemExit(f"{mode} failed, see {log}")


if __name__ == "__main__":
    run()
