"""Build each linked Rattle target in one isolated external Bazel module."""

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path


def rattle_module(plan):
    upstream = Path(
        os.environ.get("BOOTSTRAPPED_ROOT", os.environ["RATTLE_ROOT"])
    ).resolve()
    pin = (Path(os.environ["TOOLKIT"]) / "guides/revision").read_text().strip()
    if upstream.parent == Path("/nix/store") and "BOOTSTRAPPED_ROOT" in os.environ:
        if (
            not upstream.name.endswith("-rattle-" + pin)
            or digest(upstream / "rattle/build/rattle")
            != "f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0"
        ):
            raise ValueError("unexpected Nix compiler or revision")
    elif "BOOTSTRAPPED_ROOT" in os.environ:
        head = subprocess.check_output(
            ["git", "-C", upstream, "rev-parse", "HEAD"], text=True
        ).strip()
        if head != pin:
            raise ValueError("checkout differs from pinned Rattle revision")
    module = upstream / "rattle"
    if not plan and not os.access(module / "build/rattle", os.X_OK):
        raise SystemExit(
            "Unverified: missing bootstrapped compiler. See docs/toolchain.md"
        )
    return module


def check_binaries(suites, plan, *, reject_returns=False):
    module = rattle_module(plan)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work / "MODULE.bazel").write_text(
            'bazel_dep(name = "rattle")\nlocal_path_override(module_name = "rattle", path = '
            + json.dumps(str(module))
            + ")\n"
        )
        shutil.copy(module / ".bazelversion", work)
        targets = []
        for d, cases in suites:
            name = d.name
            for sub in ["src", "specs", "proofs"]:
                shutil.copytree(d / sub, work / name / sub)
            shutil.copy(d / "BUILD.bazel", work / name)
            main = work / name / "src/main.rt"
            calls = []
            for args, _ in cases:
                literals = [
                    ("&" if isinstance(arg, list) else "") + str(arg) for arg in args
                ]
                calls.append('println!("{}", run(' + ", ".join(literals) + "));")
            content = main.read_text()
            if content.count("// LAB_CALLS") != 1:
                raise ValueError("missing or duplicate call site")
            main.write_text(content.replace("// LAB_CALLS", "\n    ".join(calls)))
            targets.append(f"//{name}:{name}")
        cmd = [
            shutil.which("bazelisk") or "bazel",
            "--ignore_all_rc_files",
            "--output_base=" + str(work / "output"),
            "--batch",
            "build",
            "--keep_going",
            "--jobs=3",
        ]
        events = work / "build.json"
        if plan:
            subprocess.run(cmd + ["--nobuild"] + targets, cwd=work, check=True)
            print("Analysis only. No compiler or proof verdict.")
            return
        print("compiler", digest(module / "build/rattle"), flush=True)
        if reject_returns:
            if targets != ["//patch:patch"]:
                raise ValueError("unexpected negative target")
            bad = subprocess.run(
                cmd + targets, cwd=work, capture_output=True, text=True, check=False
            )
            log = bad.stdout + bad.stderr
            print(log, end="")
            if (
                bad.returncode != 1
                or "error: `run` has goals" not in log
                or "goal returns," not in log
            ):
                raise RuntimeError("expected rejection of patch return contract")
            return
        result = subprocess.run(
            cmd + ["--build_event_json_file=" + str(events)] + targets,
            cwd=work,
            check=False,
        )
        # A partial build can leave executable files even for failed targets.
        # Only test outputs with a successful Bazel target completion event.
        built = set()
        with events.open() as stream:
            for line in stream:
                event = json.loads(line)
                if event.get("completed", {}).get("success"):
                    built.add(event["id"]["targetCompleted"]["label"])
        failures = []
        for (d, cases), label in zip(suites, targets, strict=True):
            if label not in built:
                print(label, "no successful build verdict", flush=True)
                failures.append(label)
                continue
            binary = work / "bazel-bin" / d.name / d.name
            try:
                verify(binary, cases, work)
            except (OSError, subprocess.SubprocessError, ValueError) as error:
                print(label, "comparison failed", error, flush=True)
                failures.append(label)
        result.check_returncode()
        if failures:
            raise SystemExit("Failed targets: " + ", ".join(failures))


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def verify(binary, cases, work):
    result = subprocess.run(
        [binary], cwd=work, capture_output=True, timeout=30, check=True
    )
    expected = "".join(f"{r}\n" for _, r in cases).encode()
    if result.stderr or result.stdout != expected:
        raise ValueError(f"{binary.name} output mismatch")
    print(
        binary.name, "binary matched", len(cases), "sha256", digest(binary), flush=True
    )
