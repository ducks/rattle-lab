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
        for function, original, mutant in [
            (
                "threshold",
                "if value <= 65535 { value } else { 65535 }",
                "value % 65536",
            ),
            ("deep", "dense(w, 9, h, g, 0)", "dense(w, 6, h, g, 0)"),
            ("deep_fits", "    ok\n}", "    true\n}"),
            ("run", "\n    best\n", "\n    0\n"),
            ("drive", "let b = w[i + 1];", "let b = w[i];"),
            ("record", "buf.push((lo % 256) as u8);", "buf.push((lo / 256) as u8);"),
            ("branch", "64 + w[j]", "65 + w[j]"),
            ("suffix", "w[j] = k;", "w[j] = 0;"),
            ("trial", "w[i] = old;", "w[i] = v;"),
            ("search", "if !two { return false; }", "if two { return false; }"),
            (
                "prepare",
                "cache.push(fixed(w, w.len(), x, y))",
                "cache.push(fixed(w, w.len(), x, x))",
            ),
            ("normalize", "sub(total + 3*a, d*a)", "sub(total + 2*a, d*a)"),
            ("intercept", "sub(h + 8*old, f*old)", "sub(h + 7*old, f*old)"),
        ]:
            if source.count(original) != 1:
                raise ValueError(f"missing unique mutation site for {function}")
            spec = {
                "deep_fits": "fitsDeep",
                "record": "emit",
                "normalize": "writeRow",
                "branch": "run",
                "suffix": "edited",
                "trial": "pairAt",
                "search": "searchOK",
            }.get(function, function)
            main.write_text(source.replace(original, mutant))
            bad = subprocess.run(
                cmd, cwd=work, capture_output=True, text=True, check=False
            )
            log = bad.stdout + bad.stderr
            if function == "suffix":
                # This clause has an explicit proof term, so a rejected
                # write fails at the lemma before verdict generation.
                name = "suffix-returns-then-k-lt7-clause-unnamed-2"
                if (
                    bad.returncode != 1
                    or "`grind` found no proof" not in log
                    or f"{name} it = grind" not in log
                    or "`edited it.args.w.old" not in log
                ):
                    raise RuntimeError(log)
                print(
                    next(
                        line.strip()
                        for line in log.splitlines()
                        if f"{name} it = grind" in line
                    ),
                    flush=True,
                )
                continue
            goal = next(
                (
                    line.strip()
                    for line in log.splitlines()
                    if (
                        "goal loop-n-preserved" in line and "prepare.loop-n" in line
                        if function == "prepare"
                        else "goal returns" in line and f"specs.{spec} " in line
                    )
                ),
                None,
            )
            if (
                bad.returncode != 1
                or f"error: `{function}` has goals" not in log
                or not goal
            ):
                raise RuntimeError(log)
            print(goal, flush=True)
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
