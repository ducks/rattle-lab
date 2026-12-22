"""Specialize an adaptive repair program to the selected edit supports."""

from pathlib import Path

from repair.proof import reference

PRELUDE = Path(__file__).with_name("Inverse.antt").read_text()


def section(prefix, index):
    """A signed-pair ReLU model with one free weight k-3."""

    def parts(i):
        if i == index:
            return "(k - 3)", "(3 - k)"
        return str(max(prefix[i], 0)), str(max(-prefix[i], 0))

    out = "(459 + k)" if index == len(prefix) - 1 else str(462 + prefix[-1])
    positive, negative = [out], ["0"]
    for i in range(0, len(prefix) - 1, 4):
        p, n = parts(i + 2)
        plus, minus = [p], [n]
        for j, t in ((i, "u"), (i + 1, "v")):
            p, n = parts(j)
            plus.extend([f"{p} * {t}", f"{n} * 8"])
            minus.extend([f"{n} * {t}", f"{p} * 8"])
        activation = f"({' + '.join(plus)} - ({' + '.join(minus)}))"
        p, n = parts(i + 3)
        positive.append(f"{p} * {activation}")
        negative.append(f"{n} * {activation}")
    return f"{' + '.join(positive)} - ({' + '.join(negative)})"


def program(case, trace):
    code = [
        PRELUDE,
        f"""
abbrev goal : Net
goal u v = {reference(case["target"])}
""",
    ]
    for i, (solution, rows, witness) in enumerate(trace):
        j = solution.index
        base = case["base"]
        chosen = solution.value + 3
        bound = "0"
        comparisons = []
        for x, y, label in rows:
            point = f"{x + 8} {y + 8}"
            bound = f"larger ({bound}) (bound model{i} f {point})"
            comparisons.extend(
                [
                    f"goal {point} ≡ {label + 462}",
                    f"model{i} {chosen} {point} ≡ {label + 462}",
                ]
            )
        changes = " + ".join(
            f"delta {v + 3} {solution.patch[a] + 3}" for a, v in enumerate(base)
        )
        code.append(f"""
abbrev model{i} : ℕ → Net
model{i} k u v = {section(solution.prefix, j)}
abbrev select{i} : Net → ℕ
select{i} f = skip {base[j] + 3} ({bound})
selected{i} : select{i} goal ≡ {chosen}
selected{i} = refl
budget{i} : leb ({changes}) {case["edits"]} ≡ true
budget{i} = refl
""")
        if witness:
            x, y, got, want = witness
            point = f"{x + 8} {y + 8}"
            comparisons.extend(
                [
                    f"goal {point} ≡ {want + 462}",
                    f"model{i} {chosen} {point} ≡ {got + 462}",
                    f"eqb (model{i} {chosen} {point}) (goal {point}) ≡ false",
                ]
            )
        for r, test in enumerate(comparisons):
            code.append(f"row{i}x{r} : {test}\nrow{i}x{r} = refl\n")
    last = len(trace) - 1
    for i in reversed(range(len(trace))):
        solution, rows, witness = trace[i]
        prediction = f"model{i} (select{i} f)"
        if witness:
            x, y, _, _ = witness
            point = f"{x + 8} {y + 8}"
            prediction = f"cond (eqb ({prediction} {point}) (f {point})) ({prediction}) (run{i + 1} f)"
        code.append(f"abbrev run{i} : Net → Net\nrun{i} f = {prediction}\n")
    final = trace[-1][0].value + 3
    code.append(f"""
result0 : Agrees (run0 goal) goal
result0 = certify goal (model{last} {final}) (run0 goal) refl refl
""")
    return "".join(code)
