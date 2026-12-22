"""Build only the copied solver. Keep Bazel's large proof cache between runs."""

import argparse
import fcntl
import json
import shutil
import subprocess
from pathlib import Path

from repair.run import benchmark
from repair.synthesis import fixture
from scripts.binaries import digest, rattle_module
from solver.compare import replay


def build(work):
    module = rattle_module(False)
    print("compiler", digest(module / "build/rattle"), flush=True)
    (work / "MODULE.bazel").write_text(
        'bazel_dep(name = "rattle")\nlocal_path_override(module_name = "rattle", path = '
        + json.dumps(str(module))
        + ")\n"
    )
    version = work / ".bazelversion"
    version.unlink(missing_ok=True)
    shutil.copyfile(module / ".bazelversion", version)
    package = work / "solver"
    package.mkdir(exist_ok=True)
    shutil.copy("solver/BUILD.bazel", package)
    for folder in ("src", "specs", "proofs"):
        shutil.copytree(Path("solver") / folder, package / folder, dirs_exist_ok=True)
    main = package / "src/main.rt"
    source = main.read_text()
    if source.count("\n    best\n") != 1:
        raise ValueError("missing unique mutation site")
    cmd = [
        "bazelisk",
        "--ignore_all_rc_files",
        "--output_base=" + str(work / "output"),
        "--max_idle_secs=300",
        "build",
        "--jobs=3",
        "//solver:solver",
    ]
    try:
        main.write_text(source.replace("\n    best\n", "\n    0\n"))
        bad = subprocess.run(cmd, cwd=work, capture_output=True, text=True, check=False)
        log = bad.stdout + bad.stderr
        if (
            bad.returncode != 1
            or "error: `run` has goals" not in log
            or "goal returns," not in log
        ):
            raise RuntimeError(log)
        print(
            next(line.strip() for line in log.splitlines() if "goal returns," in line),
            flush=True,
        )
    finally:
        main.write_text(source)
    subprocess.run(cmd, cwd=work, check=True)
    return work / "bazel-bin/solver/solver"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ollo", type=Path)
    args = parser.parse_args()
    work = Path("target/solver-build")
    if work.parent.is_symlink() or work.is_symlink():
        raise ValueError("unexpected linked build directory")
    work.mkdir(parents=True, exist_ok=True)
    with (work / ".solver.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        binary = build(work.resolve())
        cases = benchmark(args.ollo) if args.ollo else [fixture()]
        print(json.dumps(replay(binary, cases), sort_keys=True))


if __name__ == "__main__":
    main()
