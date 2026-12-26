"""Paired feasibility run. See docs/pilot-protocol.md before replay."""

import json
import multiprocessing
import resource
import signal
import subprocess
import time
from itertools import islice
from pathlib import Path

from solver.adaptive import decide, outputs
from solver.deep import evaluate, trials
from solver.questions import exclude_smaller, online, optimize, rows

SEED = 2026122501
OUT = Path("target/pilot")


class Budget(Exception):
    pass


def expired(*_):
    raise TimeoutError("wall limit")


def usage():
    a, b = [
        resource.getrusage(k) for k in (resource.RUSAGE_SELF, resource.RUSAGE_CHILDREN)
    ]
    return a.ru_utime + a.ru_stime + b.ru_utime + b.ru_stime, max(
        a.ru_maxrss, b.ru_maxrss
    )


def measured(report, action, limit):
    start = time.monotonic()
    cpu, _ = usage()
    signal.signal(signal.SIGALRM, expired)
    signal.alarm(limit)
    try:
        action()
    except Budget:
        report["status"] = "budget"
    except (TimeoutError, subprocess.TimeoutExpired) as e:
        report.update(status="timeout", detail=str(e)[:120])
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as e:
        report.update(status="error", detail=repr(e)[:300])
    finally:
        signal.alarm(0)
    end, rss = usage()
    report.update(
        wall=round(time.monotonic() - start, 3), cpu=round(end - cpu, 3), rss_kib=rss
    )


def arm(job):
    i, method, (target, base, points) = job
    observed = []
    report = {
        "case": i,
        "method": method,
        "rows": observed,
        "target": target,
        "base": base,
    }

    def ask(x, y):
        if len(observed) >= 32:
            raise Budget
        z = evaluate(target, x, y)
        observed.append([x, y, z])
        return z

    def run():
        if method == "planner":
            fixed, trace, rivals = online(base, ask)
            if trace != observed:
                raise ValueError("trace mismatch")
            report.update(fixed=fixed, rivals=rivals)
            decision = decide(base, observed)
        else:
            while (decision := decide(base, observed, "architecture"))[
                "status"
            ] == "query":
                if method == "random":
                    ask(*points[len(observed)])
                else:
                    ask(*decision["input"])
        report["status"] = decision["status"]
        if "weights" in decision:
            report["patch"] = decision["weights"]

    measured(report, run, 45)
    if "patch" in report:
        report["wrong_inputs"] = sum(
            a != b for a, b in zip(outputs(report["patch"]), outputs(target))
        )
    return report


def optimum(trial):
    result = {"case": trial["case"], "method": "optimum"}

    def run():
        grid = outputs(trial["target"])
        ids, rivals = optimize(grid, [], trial["rivals"])
        result.update(rows=rows(grid, ids), rivals=rivals)
        exclude_smaller(grid, [], rivals, len(ids))
        result.update(status="lower_checked", patch=trial["patch"])

    measured(result, run, 30)
    return result


def record(item):
    key = str(item["case"]) + "-" + item["method"]
    (OUT / (key + ".json")).write_text(json.dumps(item) + "\n")
    print(
        key,
        item["status"],
        len(item.get("rows", [])),
        item["wall"],
        item.get("detail", ""),
        flush=True,
    )


def main():
    OUT.mkdir(exist_ok=True)
    cases = list(islice(trials(SEED), 10))
    jobs = [
        (i, m, c)
        for i, c in enumerate(cases)
        for m in ("planner", "previous", "random")
    ]
    eligible = []
    with multiprocessing.get_context("spawn").Pool(3, maxtasksperchild=1) as pool:
        for result in pool.imap_unordered(arm, jobs):
            record(result)
            if result["method"] == "planner" and result.get("wrong_inputs") == 0:
                eligible.append(result)
        for result in pool.imap_unordered(
            optimum, sorted(eligible, key=lambda r: r["case"])
        ):
            record(result)


if __name__ == "__main__":
    main()
