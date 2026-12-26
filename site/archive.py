"""Assemble the local archive without writing into the parent checkout."""

import shutil
import subprocess
import tempfile
from hashlib import sha256
from pathlib import Path

import tomllib

lab = Path(__file__).resolve().parent.parent
parent = lab.parent / "moist-research"
site = lab / "target/site/rattle"
dest = lab / "target/site-archive"
with tempfile.TemporaryDirectory(dir=lab / "target") as temp:
    root = Path(temp)
    for path in ("content", "templates", "data", "static", "scripts"):
        shutil.copytree(parent / path, root / path)
    shutil.copy(parent / "config.toml", root)
    registry = root / "data/projects.toml"
    pin = sha256((site / "project.json").read_bytes()).hexdigest()
    spec = tomllib.loads(registry.read_text())["rattle"]
    if spec["sha256"] != pin:
        raise SystemExit(f"Review the build and update the parent rattle pin to {pin}")
    prefix, project = registry.read_text().split("[rattle]", 1)
    registry.write_text(
        prefix + "[rattle]" + project.replace("enabled = false", "enabled = true", 1)
    )
    for args in (
        ["python3", "scripts/catalog.py", "--write"],
        ["zola", "build"],
        ["python3", "scripts/projects.py", "public", "--local", "rattle", str(site)],
    ):
        subprocess.run(args, cwd=root, check=True)
    assert 'href="/rattle/"' in (root / "public/research/rattle/index.html").read_text()
    assert "/research/rattle/" in (root / "public/research/index.html").read_text()
    if dest.exists():
        shutil.rmtree(dest)
    (root / "public").rename(dest)
