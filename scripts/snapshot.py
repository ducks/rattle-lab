"""Print the identity of the current proof inputs and transcripts for review."""

import hashlib
from pathlib import Path

files = [Path("flake.nix"), Path("flake.lock"), Path("docs/compiler.log")]
for root in ["scripts", "examples", "ollo", "repair", "solver", "controlled"]:
    files += [
        p for p in Path(root).rglob("*") if p.is_file() and "__pycache__" not in p.parts
    ]
for path in sorted(files):
    print(hashlib.sha256(path.read_bytes()).hexdigest(), "  ", path, sep="")
