"""Emit and independently replay the six locked finite experiments."""

import csv
import io
import json
import os
import platform
import resource
import sys
import time
from pathlib import Path

from controlled import baseline, models
from controlled.engine import (
    contracts,
    evaluate,
    partition,
    replay,
    require,
    search,
    solve,
)
from controlled.mutations import controls

ARCHIVE = Path("controlled/evidence")
OUTPUT = baseline.ROOT / "latest"
LOCK = Path("controlled/lock.json")


def identities():
    return baseline.inputs() | {
        name: baseline.digest(Path(name))
        for name in (
            "controlled/contracts.json",
            "controlled/engine.py",
            "controlled/models.py",
            "controlled/run.py",
            "controlled/mutations.py",
            "solver/deep.py",
            "solver/certificate.py",
            "solver/specs/Lib.antt",
            "repair/proof.py",
        )
    }


def locked():
    require(json.loads(LOCK.read_text()) == identities(), "contract or source drift")
    return contracts()


def write(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")


def inputs_ok(info):
    require(
        info["inputs"] == baseline.inputs()
        and info["revision"] == Path("repair/revision").read_text().strip(),
        "baseline drift",
    )
    for name in ("test", "prove"):
        require(
            info["checks"][name]["status"] == "PASS"
            and info["checks"][name]["exit"] == 0,
            "baseline failure",
        )
    binary = info["checks"]["compare"]
    if binary["status"] == "PASS":
        require(
            binary["exit"] == 0
            and binary["compiler"] == baseline.COMPILER
            and len(binary["binary"]) == 64,
            "compiler evidence",
        )
    else:
        require(
            binary["status"] == "BLOCKED" and "reason" in binary,
            "binary replay failure",
        )


def table(rows):
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(["x", "y", "baseline", "target", "partition", "candidate", "pass"])
    writer.writerows(rows)
    return buf.getvalue()


def details(c, rows, attempts):
    result = {}
    if "control" in c:
        control, observations = evaluate(c, rows, c["control"])
        require(not control["valid"], "negative control passed")
        result["control"] = control
        result["control_failures"] = [r for r in observations if not r[-1]]
    if "classes" in c:
        result["classes"] = {}
        for label, ids in c["classes"].items():
            group = [a for a in attempts if a["edits"][0][0] in ids]
            result["classes"][label] = {
                "attempts": len(group),
                "feasible": sum(a["valid"] for a in group),
                "regressing_patches": sum(
                    a["counts"]["preserve"][0] < a["counts"]["preserve"][1]
                    for a in group
                ),
            }
    if c["id"] == "CP-005":
        result["limited"] = solve(c, rows, cap=1)
        result["invalid"] = solve(c, rows + [[*rows[0][:3], 99, "repair"]])
        result["relaxed"] = solve(dict(c, allowed=[2, 4]), rows)
        require(
            [result[k]["status"] for k in ("limited", "invalid", "relaxed")]
            == ["UNKNOWN", "INVALID", "SAT"],
            "decision status",
        )
    return result


def experiment(c):
    rows = partition(c)
    cert, attempts = search(c, rows)
    replay(c, rows, cert, attempts)
    best = cert["best"]
    if "witness" in c:
        require(
            best and c["witness"] == best["vector"], "winner differs from declaration"
        )
    else:
        require(cert["status"] == "UNSAT", "unexpected feasible repair")
    chosen = c["witness"] if best else c["control"]
    candidate, observed = evaluate(c, rows, chosen)
    if c["id"] == "CP-001":
        require(
            candidate["counts"]
            == {"repair": [136, 136], "preserve": [153, 153], "heldout": [0, 0]},
            "baseline mismatch",
        )
    text, n = models.source(c, rows, attempts, chosen)
    summary = {
        "contract": c,
        "certificate": cert,
        "displayed": candidate,
        "claim_count": n,
        **details(c, rows, attempts),
    }
    return summary, attempts, table(observed), text


def hashes(root):
    return {
        str(p.relative_to(root)): baseline.digest(p)
        for p in sorted(root.rglob("*"))
        if p.is_file() and p != root / "manifest.json"
    }


def generate():
    start = time.monotonic()
    items = locked()
    info = json.loads((baseline.ROOT / "baseline.json").read_text())
    inputs_ok(info)
    require(info["tools"] == baseline.tools(), "tool drift")
    for mode, record in info["checks"].items():
        if record["status"] == "PASS":
            require(
                baseline.digest(baseline.ROOT / (mode + ".log"))
                == record["log_sha256"],
                "stale replay log",
            )
    OUTPUT.mkdir(exist_ok=True)
    write(OUTPUT / "baseline.json", info)
    matrix = controls()
    for c in items:
        folder = OUTPUT / c["id"]
        folder.mkdir(exist_ok=True)
        times = []
        previous = None
        for _ in range(3):
            t = time.monotonic()
            values = experiment(c)
            if previous is not None:
                require(previous == values, "non-deterministic search")
            previous = values
            times.append(round(time.monotonic() - t, 6))
        summary, attempts, points, text = values
        (folder / "points.csv").write_text(points)
        (folder / "model.antt").write_text(text)
        (folder / "attempts.jsonl").write_text(
            "".join(json.dumps(a, sort_keys=True) + "\n" for a in attempts)
        )
        checks = models.verify(text)
        matrix[c["id"] + " false equality"] = ["AnTT", "TypeMismatch in result0"]
        compiled = (
            info["checks"]["compare"]["status"] if c["id"] == "CP-001" else "NOT_RUN"
        )
        run = {
            **summary,
            "checks": checks,
            "compiled": compiled,
            "search_and_replay_seconds": times,
            "model_sha256": baseline.digest(folder / "model.antt"),
        }
        write(folder / "run.json", run)
        print(
            c["id"],
            summary["certificate"]["status"],
            "model checks",
            len(checks),
            flush=True,
        )
    write(OUTPUT / "mutations.json", matrix)
    manifest = {
        "version": 1,
        "lock": baseline.digest(LOCK),
        "files": hashes(OUTPUT),
        "python": platform.python_version(),
        "machine": platform.machine(),
        "cpus": os.cpu_count(),
        "seconds_excluding_baseline": round(time.monotonic() - start, 3),
        "max_child_rss_kib": resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
    }
    write(OUTPUT / "manifest.json", manifest)
    check(OUTPUT)


def check(root=ARCHIVE):
    items = locked()
    manifest = json.loads((root / "manifest.json").read_text())
    require(
        manifest["version"] == 1 and manifest["lock"] == baseline.digest(LOCK),
        "manifest version or lock",
    )
    require(manifest["files"] == hashes(root), "artifact integrity")
    info = json.loads((root / "baseline.json").read_text())
    inputs_ok(info)
    matrix = controls()
    for c in items:
        folder = root / c["id"]
        run = json.loads((folder / "run.json").read_text())
        summary, attempts, points, text = experiment(c)
        require(all(run[k] == v for k, v in summary.items()), "summary mismatch")
        require(
            [
                json.loads(line)
                for line in (folder / "attempts.jsonl").read_text().splitlines()
            ]
            == attempts,
            "attempt drift",
        )
        require((folder / "points.csv").read_text() == points, "point drift")
        require(
            (folder / "model.antt").read_text() == text
            and run["model_sha256"] == baseline.digest(folder / "model.antt"),
            "model drift",
        )
        require(
            [(v["case"], v["exit"]) for v in run["checks"]]
            == [("positive", 0), ("core", 0), ("wrong", 1)],
            "proof status",
        )
        require(
            run["compiled"]
            == (
                info["checks"]["compare"]["status"]
                if c["id"] == "CP-001"
                else "NOT_RUN"
            ),
            "parity scope",
        )
        matrix[c["id"] + " false equality"] = ["AnTT", "TypeMismatch in result0"]
    require(
        json.loads((root / "mutations.json").read_text()) == matrix, "mutation drift"
    )
    print("Replayed six finite searches and checked recorded evidence integrity")


if __name__ == "__main__":
    if sys.argv[1:] == ["check"]:
        check()
    elif sys.argv[1:] == ["run"]:
        generate()
    elif sys.argv[1:] == ["mutations"]:
        print(json.dumps(controls(), indent=2))
    else:
        raise SystemExit("expected check, run or mutations")
