"""Build and run the independently verified architecture checker on Linux x86-64."""

import argparse
import hashlib
import io
import os
import subprocess
import tempfile
import urllib.request
import zipfile
from contextlib import contextmanager
from pathlib import Path

from solver.adaptive import INDEX, outputs, validate_base, validate_rows

VERSION = "0.2026.12.20.7c69201"
RUST = "1.100.1-x86_64-unknown-linux-gnu"
URL = f"https://github.com/verus-lang/verus/releases/download/release/{VERSION}/verus-{VERSION}-x86-linux.zip"
SHA = "eadaef1792343e7bb8c220d63411d228d898085f5a66bca79e15754cf443b365"
ARCHIVE = Path("target/verus.zip")
SOURCE = Path("solver/exhaustion.rs")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def release(fetch=False):
    if not ARCHIVE.exists():
        if not fetch:
            raise ValueError("missing pinned Verus archive, run make verus-setup")
        with urllib.request.urlopen(URL, timeout=90) as response:
            data = response.read()
        if digest(data) != SHA:
            raise ValueError("unexpected Verus download")
        ARCHIVE.parent.mkdir(exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=ARCHIVE.parent, delete=False) as temp:
            temp.write(data)
        Path(temp.name).replace(ARCHIVE)
    data = ARCHIVE.read_bytes()
    if digest(data) != SHA:
        raise ValueError("unexpected Verus archive digest")
    return data


def verify(root, source, compile_binary):
    tools = root / "verus-x86-linux"
    env = {
        k: os.environ[k]
        for k in ("HOME", "PATH", "RUSTUP_HOME", "CARGO_HOME", "TMPDIR", "LANG")
        if k in os.environ
    }
    env.update(RUSTUP_TOOLCHAIN=RUST, VERUS_Z3_PATH=str(tools / "z3"))
    (root / "search.rs").write_bytes(source)
    cmd = [tools / "verus", "--no-cheating", "--triggers-mode", "silent", "search.rs"]
    if compile_binary:
        cmd.extend(["--compile", "-O", "-o", "checker"])
    return subprocess.run(
        cmd, cwd=root, env=env, text=True, capture_output=True, timeout=120, check=False
    )


@contextmanager
def checker():
    source = SOURCE.read_bytes()
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp).resolve()
        with zipfile.ZipFile(io.BytesIO(release())) as archive:
            archive.extractall(root)
        for name in ("verus", "rust_verify", "z3"):
            (root / "verus-x86-linux" / name).chmod(0o700)
        proof = verify(root, source, True)
        if (
            proof.returncode
            or proof.stdout.strip() != "verification results:: 43 verified, 0 errors"
            or not (root / "checker").is_file()
        ):
            raise ValueError(
                f"exhaustion proof build failed: {proof.stdout} {proof.stderr}"[:1600]
            )
        yield root / "checker", digest(source), proof.stdout.strip()


def payload(patch, rows):
    validate_base(patch)
    validate_rows(rows)
    if not rows:
        raise ValueError("expected nonempty observations")
    pairs = [v for x, y, z in rows for v in (INDEX[x, y], z)]
    return " ".join(map(str, (*patch, *outputs(patch), *pairs))).encode()


def verdict(binary, data):
    result = subprocess.run(
        [binary], input=data, env={}, capture_output=True, timeout=60, check=True
    )
    if result.stderr or result.stdout not in (b"true\n", b"false\n"):
        raise ValueError("malformed exhaustion verdict")
    return result.stdout == b"true\n"


def certify_architecture(patch, rows):
    data = payload(patch, rows)
    with checker() as (binary, source, _):
        if not verdict(binary, data):
            raise ValueError("independent checker refused architecture exhaustion")
        return {"verus": VERSION, "source_sha256": source, "input_sha256": digest(data)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--fetch", action="store_true", help="Download the pinned verifier if absent"
    )
    args = parser.parse_args()
    if args.fetch:
        release(fetch=True)
    with checker() as (_, source, summary):
        print(VERSION, source, summary)
