"""Replay only completed proposals and bounded optimum claims from the pilot."""

import json
import multiprocessing
import tempfile
import time
from pathlib import Path

from solver.certificate import certify
from solver.deep import compare
from solver.exhaustion import VERSION, checker, digest, payload, verdict
from solver.pilot import OUT, SEED, measured, usage
from solver.run import BINARY


def stage(function):
    result = {}

    def run():
        result.update(value=function(), status="passed")

    measured(result, run, 120)
    return result


def verify(job):
    path, binary = job
    entry = json.loads(path.read_text())
    if "patch" not in entry:
        return entry
    patch, rows = entry["patch"], entry["rows"]
    if entry["method"] != "optimum":
        base = entry["base"]
        if entry["status"] == "repair":

            def execute():
                with tempfile.TemporaryDirectory() as root:
                    actual = compare(
                        BINARY.resolve(), Path(root) / "request", base, rows
                    )
                    if actual != patch:
                        raise ValueError("Rattle edit mismatch")
                    return actual

            entry["rattle"] = stage(execute)
        entry["antt"] = stage(lambda: certify(base, rows, patch))

    def exhaust():
        data = payload(patch, rows)
        if not verdict(binary, data):
            raise ValueError("rival found")
        return digest(data)

    entry["exhaustion"] = stage(exhaust)
    return entry


def main():
    paths = []
    for i in range(10):
        plan = OUT / f"{i}-planner.json"
        paths.extend([plan, OUT / f"{i}-previous.json", OUT / f"{i}-random.json"])
        if json.loads(plan.read_text()).get("wrong_inputs") == 0:
            paths.append(OUT / f"{i}-optimum.json")
    start = time.monotonic()
    cpu, _ = usage()
    with checker() as (binary, sha, proof):
        end, rss = usage()
        report = {
            "seed": SEED,
            "protocol": digest(Path("docs/pilot-protocol.md").read_bytes()),
            "verus": VERSION,
            "proof": proof,
            "source": sha,
            "rattle_binary": digest(BINARY.read_bytes()),
            "build": {
                "wall": round(time.monotonic() - start, 3),
                "cpu": round(end - cpu, 3),
                "rss_kib": rss,
            },
            "runs": [],
        }
        print(proof, report["build"], flush=True)
        with multiprocessing.get_context("spawn").Pool(2, maxtasksperchild=1) as pool:
            for item in pool.imap_unordered(verify, [(p, binary) for p in paths]):
                print(
                    item["case"],
                    item["method"],
                    item["status"],
                    *[
                        item[s]["status"]
                        for s in ("rattle", "antt", "exhaustion")
                        if s in item
                    ],
                    flush=True,
                )
                report["runs"].append(item)
                report["runs"].sort(key=lambda x: (x["case"], x["method"]))
                (OUT / "results.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
