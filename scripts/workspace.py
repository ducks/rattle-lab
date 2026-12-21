"""Materialize a writable migration workspace without copying the toolkit into Git."""

import argparse
import json
import shutil
import subprocess
from pathlib import Path

from lab import ORDER, ROOT


def initialize(name, output):
    source = ROOT / "examples" / name
    subprocess.run(
        [
            "rewrite-in-rattle",
            "init",
            "--from",
            "python",
            "--source",
            source,
            "--output",
            output,
        ],
        check=True,
    )
    for item in (
        "src",
        "specs",
        "proofs",
        "BUILD.bazel",
        "Property.antt",
        "Reject.antt",
    ):
        path = source / item
        dest = output / "rattle" / item
        if path.is_dir():
            shutil.copytree(path, dest)
        else:
            shutil.copyfile(path, dest)
    for artifact in (source / "artifacts").iterdir():
        shutil.copyfile(artifact, output / "artifacts" / artifact.name)
    shutil.copyfile(
        ROOT / ".arf/specs" / f"{name}.arf", output / ".arf/specs/migration.arf"
    )
    (output / ".arf/roadmap.arf").write_text(f"""schema_version = 2
status = "ready"
what = "Reproduce the {name} reference experiment"
why = "Keep the implementation verdict separate from model evidence"
[[steps]]
order = 1
spec = "migration"
summary = "Replay the reference and inspect open implementation obligations"
depends_on = []
""")
    (output / "docs").mkdir()
    shutil.copyfile(ROOT / "docs/feasibility.md", output / "docs/feasibility.md")
    metadata = json.loads((output / "migration.json").read_text())
    if Path(metadata["source"]) != source.resolve():
        raise ValueError("wrong workspace source")
    with (output / "AGENTS.md").open("a") as f:
        f.write(
            "\nLab overlay after initialization. The reference bundle includes a proposed port. "
            "Read artifacts/verification.md. Paths in the ledger are relative to the original "
            "example directory in migration.json. Run replay commands at its lab root. "
            "Keep edits in this workspace. See the recorded binary verdict. Rebuild after edits.\n"
        )
    shutil.copyfile(output / "AGENTS.md", output / "CLAUDE.md")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("name", choices=ORDER)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    initialize(args.name, args.output)
