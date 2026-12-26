"""Compare both question sets with the existing Rattle executable and a baseline."""

import json
from pathlib import Path

from solver.adaptive import decide, outputs
from solver.deep import compare, evaluate, trials
from solver.questions import online
from solver.run import BINARY


def main():
    target, base, _ = next(trials(418))
    expected = outputs(target)
    for name in ("online", "global"):
        case = json.loads(Path(f"target/questions-{name}.json").read_text())
        patch = compare(
            BINARY.resolve(),
            Path(f"target/{name}-request.json").resolve(),
            base,
            case["rows"],
        )
        if case["base"] != base or patch is None or outputs(patch) != expected:
            raise ValueError("executable mismatch")
        print("Rattle", name, len(case["rows"]), patch)
    observed = []
    while (d := decide(base, observed, "architecture"))["status"] == "query":
        x, y = d["input"]
        observed.append([x, y, evaluate(target, x, y)])
    if d["status"] != "repair" or outputs(d["weights"]) != expected:
        raise ValueError("wrong baseline")
    print("Existing policy from zero observations", len(observed))

    # Corrupt the first confirmation after the two initial queries.
    calls = []

    def corrupt(x, y):
        calls.append((x, y))
        return evaluate(target, x, y) + int(len(calls) == 3)

    try:
        online(base, corrupt)
    except ValueError as error:
        if str(error) != "oracle rejected provisional repair" or len(calls) != 3:
            raise
        print("Stopped on contradictory third answer")
    else:
        raise ValueError("accepted contradictory answer")


if __name__ == "__main__":
    main()
