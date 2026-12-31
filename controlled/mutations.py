"""Each control has a particular expected rejection, never a generic failure."""

from unittest.mock import patch as replace

from controlled.engine import (
    apply,
    contracts,
    evaluate,
    partition,
    patch,
    replay,
    require,
    search,
    solve,
)


def controls():
    first, unit, _, damage, impossible, _ = contracts()
    results = {}

    def reject(name, layer, reason, fn):
        try:
            fn()
        except ValueError as error:
            if str(error) != reason:
                raise
            results[name] = [layer, reason]
        else:
            raise ValueError("surviving mutation: " + name)

    def must_pass(c, w):
        a, _ = evaluate(c, partition(c), w)
        require(
            a["counts"]["repair"][0] == a["counts"]["repair"][1], "unresolved repair"
        )
        require(a["valid"], "preservation regression")

    for name, w in (
        ("wrong weight index", [0, 2, -3, -3, 2]),
        ("wrong bias", [-2, 2, 0, -3, 2]),
        ("sign flip", [-2, 2, 1, -3, 2]),
    ):
        reject(name, "oracle", "unresolved repair", lambda w=w: must_pass(unit, w))
    for name, edits, reason in (
        ("out of range", [(2, 4)], "scalar range or type"),
        ("invalid type", [(2, True)], "scalar range or type"),
        ("extra scalar", [(2, -1), (3, -2)], "budget"),
        ("duplicate edit", [(2, -1), (2, 1)], "duplicate"),
        ("no-op", [(2, -3)], "no-op"),
        ("forbidden layer", [(4, 0)], "location"),
    ):
        reject(
            name,
            "validation",
            reason,
            lambda edits=edits, name=name: apply(
                unit if name == "extra scalar" else first, edits
            ),
        )
    reject(
        "changed architecture",
        "validation",
        "architecture",
        lambda: patch(first, first["base"] + [1]),
    )
    reject(
        "repair only",
        "oracle",
        "preservation regression",
        lambda: must_pass(damage, damage["control"]),
    )
    rows = partition(impossible)
    for name, changed, reason in (
        ("omitted row", rows[:-1], "incomplete or changed domain"),
        (
            "contradiction",
            rows + [[*rows[0][:3], 99, "repair"]],
            "contradictory labels",
        ),
    ):
        require(
            solve(impossible, changed) == {"status": "INVALID", "reason": reason},
            "invalid status",
        )
        results[name] = ["validation", reason]
    cert, items = search(unit, partition(unit))
    reject(
        "bogus UNSAT",
        "replay",
        "false certificate",
        lambda: replay(unit, partition(unit), dict(cert, status="UNSAT"), items),
    )
    reject(
        "missing witness",
        "replay",
        "incomplete certificate",
        lambda: replay(unit, partition(unit), cert, items[:-1]),
    )
    with replace(
        "controlled.engine.forward",
        side_effect=lambda w, x, y: w[-1] + w[3] * (w[0] * x + w[1] * y + w[2]),
    ):
        reject("missing ReLU", "oracle", "reference mismatch", lambda: partition(first))
    return results
