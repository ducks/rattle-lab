"""Request a distinguishing label or return a decision for a trusted JSON file."""

import argparse
import json
import subprocess
from collections import Counter
from pathlib import Path

from solver.challenge import challenges
from solver.deep import candidates, evaluate
from solver.scale import GRID

INDEX = {xy: i for i, xy in enumerate(GRID)}


def outputs(weights):
    return tuple(evaluate(weights, *xy) for xy in GRID)


def validate_base(base):
    if (
        not isinstance(base, list)
        or len(base) != 15
        or any(type(w) is not int or abs(w) > 3 for w in base)
    ):
        raise ValueError("expected 15 integer weights in [-3,3]")


def behaviors(base):
    """Keep the first representative, with the unchanged network first."""
    validate_base(base)
    groups = {outputs(base): base}
    for _, patch in candidates(base):
        groups.setdefault(outputs(patch), patch)
    return groups


def distinguish(pool):
    """Minimize worst remaining class count. No access to oracle or target."""

    def worst(i):
        return max(Counter(row[i] for row in pool).values())

    return min(range(len(GRID)), key=worst)


def observe(pool, i, label):
    return [row for row in pool if row[i] == label]


def validate_rows(rows):
    if not isinstance(rows, list) or len(rows) > len(GRID):
        raise ValueError("expected up to 289 observations")
    seen = set()
    for row in rows:
        if (
            not isinstance(row, list)
            or len(row) != 3
            or any(type(v) is not int for v in row)
        ):
            raise ValueError("expected integer [x,y,label]")
        x, y, z = row
        if (x, y) not in INDEX or abs(z) > 1857:
            raise ValueError("observation outside bounded domain")
        if (x, y) in seen:
            raise ValueError("duplicate input")
        seen.add((x, y))


def decide(base, rows, guard=None):
    validate_rows(rows)
    groups = behaviors(base)
    pool = list(groups)
    for x, y, z in rows:
        pool = observe(pool, INDEX[x, y], z)
    if not pool:
        return {"status": "inconsistent"}
    if len(pool) == 1:
        if guard == "architecture":
            from solver.structure import alternative

            question = alternative(pool[0], rows)
            if question is not None:
                question["provisional"] = groups[pool[0]]
                return question
        elif guard is not None:
            question = next(challenges(base, rows, pool[0], guard), None)
            if question is not None:
                return {
                    "status": "query",
                    "input": list(GRID[question]),
                    "challenge": guard,
                }
        patch = groups[pool[0]]
        return {"status": "keep" if patch == base else "repair", "weights": patch}
    i = distinguish(pool)
    return {
        "status": "query",
        "input": list(GRID[i]),
        "behaviors": len(pool),
        "worst_remaining": max(Counter(row[i] for row in pool).values()),
    }


def regression():
    """Repeat the earlier 17-label regression with the unchanged base as oracle."""
    case = json.loads(Path("solver/deep.json").read_text())["regression"]
    base = case["base"]
    rows = case["rows"].copy()
    extra = []
    while True:
        decision = decide(base, rows)
        if decision["status"] != "query":
            if decision["status"] != "keep":
                raise ValueError("regression unresolved")
            return extra
        x, y = decision["input"]
        row = [x, y, evaluate(base, x, y)]
        extra.append(row)
        rows.append(row)


def check_result(base, rows, guard, decision):
    """Publish a checked decision only after all required checks succeed."""
    result = decision.copy()
    if "alternative" in result:
        from solver.structure import certify_pair

        result["checked_project_sha256"] = certify_pair(rows, result)
        result["proof_scope"] = "two_fitting_networks_disagree"
    if "weights" in result:
        from solver.certificate import certify

        result["checked_project_sha256"] = certify(base, rows, result["weights"])
        if guard == "architecture":
            from solver.exhaustion import certify_architecture

            result["exhaustion"] = certify_architecture(result["weights"], rows)
            result["proof_scope"] = "all_bounded_2_2_2_1_networks"
        elif guard:
            result["proof_scope"] = "zero_or_one_edit_agreement"
    if result["status"] == "inconsistent":
        from solver.certificate import certify_refusals

        result["checked_project_sha256"] = certify_refusals([(base, rows)])
        result["proof_scope"] = "no_zero_or_one_edit_fits"
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", type=Path)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Replay model proofs and independently verify architecture acceptance with Verus",
    )
    parser.add_argument(
        "--guard",
        choices=["two", "grid", "architecture"],
        help="Check two edits, all remaining inputs, or the entire architecture",
    )
    args = parser.parse_args()
    try:
        request = json.loads(args.request.read_text())
        base, rows = request["base"], request["rows"]
        result = decide(base, rows, args.guard)
        if args.check:
            result = check_result(base, rows, args.guard, result)
        print(json.dumps(result))
    except (OSError, subprocess.SubprocessError) as error:
        parser.error(f"no decision, tool failed: {error}")
    except (KeyError, ValueError, TypeError) as error:
        parser.error(str(error))
