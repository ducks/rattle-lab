"""Check the executable spec and the general interval theorem in one module."""

import hashlib
from pathlib import Path

from repair.proof import check


def source():
    imports = {}
    bodies = []
    for file in (
        "repair/Complete.antt",
        "solver/specs/Lib.antt",
        "solver/Bridge.antt",
        "solver/Normalize.antt",
        "solver/Encoder.antt",
        "solver/Search.antt",
    ):
        for line in Path(file).read_text().splitlines():
            if line.startswith("from "):
                module, names = line.split(" use ")
                imports.setdefault(module, {}).update(dict.fromkeys(names.split(", ")))
            else:
                bodies.append(line)
    lines = [f"{module} use {', '.join(names)}" for module, names in imports.items()]
    return "\n".join([*lines, *bodies, ""])


if __name__ == "__main__":
    body = source()
    print("project", hashlib.sha256(body.encode()).hexdigest())
    check(body, header="")
    print("Stream refinement passed AnTT and core replay")
