"""Build a checked local source snapshot, including the input identities."""

import hashlib
import subprocess
import tarfile
import tempfile
from pathlib import Path

target = Path("target")
if target.is_symlink():
    raise SystemExit("Refusing a linked output directory")
target.mkdir(exist_ok=True)
inputs = [
    Path(line.split("  ", 1)[1])
    for line in Path("evidence.sha256").read_text().splitlines()
]
inputs.extend(
    map(
        Path,
        [
            ".gitignore",
            "README.md",
            "LICENSE",
            "AGENTS.md",
            "evidence.sha256",
            "Makefile",
            "CHANGELOG.md",
            "VERSION",
        ],
    )
)
for folder in (".arf", "docs", ".github"):
    inputs += [p for p in Path(folder).rglob("*") if p.is_file() and p not in inputs]
version = Path("VERSION").read_text().strip()
if not version or f"## {version}\n" not in Path("CHANGELOG.md").read_text():
    raise ValueError("Missing version notes")
with tempfile.TemporaryDirectory(dir=target) as tmp:
    archive = Path(tmp) / "rattle-lab.tar.gz"
    with tarfile.open(archive, "w:gz") as tar:
        for path in sorted(set(inputs)):
            if path.is_symlink() or not path.is_file():
                raise ValueError(path)
            tar.add(path)
    with tarfile.open(archive) as tar:
        tar.extractall(Path(tmp) / "check", filter="data")
    subprocess.run(
        ["sha256sum", "--quiet", "-c", "evidence.sha256"],
        cwd=Path(tmp) / "check",
        check=True,
    )
    checksum = archive.with_suffix(".gz.sha256")
    checksum.write_text(
        hashlib.sha256(archive.read_bytes()).hexdigest() + "  " + archive.name + "\n"
    )
    for file in (archive, checksum):
        file.replace(target / file.name)
