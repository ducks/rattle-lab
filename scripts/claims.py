"""Translate characterized inputs into closed equalities, outside the theorem text."""


def equality(i, call, value):
    return f"\ncase{i} : {call} ≡ {value}\ncase{i} = refl\n"


def claims(name, cases):
    out = []
    for i, (args, value) in enumerate(cases):
        if name == "search":
            xs, key = args
            if len(xs) > 16:
                continue
            items = " ∷ ".join([*map(str, xs), "[]"])
            call = f"run (λ j. get_or ({items}) j 0) {len(xs)} {key}"
        else:
            call = "run " + " ".join(map(str, args))
        out.append(equality(i, call, value))
    print(name, "concrete model equalities", len(out), flush=True)
    return "".join(out)


def binding(case):
    """Bind the external signed arrays to named, checked AnTT records."""
    text = ""
    for field, term in [("base", "before"), ("target", "after")]:
        a, b, c, d, e = case[field]
        if a != -b or e != 2 or c > 0 or d > 0 or b < 0:
            raise ValueError("outside signed encoding")
        text += f"\n{term}Exact : {term} ≡ weights {-a} {b} {-c} {-d} {e}\n{term}Exact = refl\n"
    return text
