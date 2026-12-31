"""Build a relocatable Moist Research project from local lab records."""

import hashlib
import json
import os
import re
import shutil
from html import escape as e
from itertools import combinations_with_replacement
from pathlib import Path
from zipfile import ZipFile

import tomllib

from solver import threshold

SITE = Path(__file__).resolve().parent
ROOT = SITE.parent
OUT = ROOT / "target/site/rattle"
LAB = "https://github.com/ducks/rattle-lab"
BASE = "https://research.getmoist.dev/rattle/"
REV = (ROOT / "repair/revision").read_text().strip()
DATA = tomllib.loads((SITE / "catalog.toml").read_text())
STUDIES = {s["id"]: s for s in DATA["study"]}
SERIES = [STUDIES[key] for key in ("RL-008", "RL-009", "RL-010")]
LEAD = "Proof-first experiments in programming, verification and agent-assisted engineering."
NAV = ["Experiments", "Examples", "Notes", "Papers", "About"]
DISCLOSURE = "Rattle Labs is an independent Moist Research project and is not affiliated with Anthropic. Third-party project names are used descriptively."


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def link(s):
    return f"experiments/{s['slug']}/"


def page(route, title, description, body):
    prefix = "../" * route.count("/") or "./"
    canonical = BASE + route
    label = (e(title) + " · " if route else "") + "Rattle Labs — Moist Research"
    nav = ""
    for name in NAV:
        dest = name.lower() + "/"
        current = (
            ' aria-current="page"'
            if route == dest
            else (' aria-current="location"' if route.startswith(dest) else "")
        )
        nav += f'<a href="@/{dest}"{current}>{name}</a>'
    html = f"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{label}</title><meta name="description" content="{e(description)}">
<link rel="canonical" href="{canonical}">
<meta property="og:title" content="{label}"><meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{canonical}"><meta property="og:type" content="website">
<meta property="og:image" content="{BASE}assets/rattle-hero.png">
<script src="@/theme.js"></script><link rel="stylesheet" href="@/style.css"><script defer src="@/lab.js"></script></head>
<body><a class="skip" href="#main">Skip to content</a>
<header><a href="https://research.getmoist.dev/" class="parent"><img width="230" height="62" src="@/assets/moist-research.png" alt="Moist Research"></a>
<span class="slash" aria-hidden="true">/</span><a href="@/" class="brand">Rattle Labs</a>
<nav aria-label="Research">{nav}<a class="terminal" href="{LAB}" aria-label="Rattle Lab source on GitHub">
<svg aria-hidden="true" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" stroke-linecap="round">
<path d="m4 6 6 6-6 6M15 6v12"/>
</svg></a></nav>
<button class="theme" hidden aria-label="Dark mode" aria-pressed="false">
<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2">
<path class="moon" d="M21 14A9 9 0 0 1 10 3a9 9 0 1 0 11 11Z"/>
<g class="sun"><circle cx="12" cy="12" r="5"/><path d="M12 1v3m0 16v3M1 12h3m16 0h3M4 4l2 2m12 12 2 2M4 20l2-2M18 6l2-2"/></g>
</svg></button></header>
<main id="main">{body}</main>
<footer><a href="https://research.getmoist.dev/">← Moist Research</a><p>{DISCLOSURE}</p><a href="{LAB}">Source ↗</a></footer></body></html>"""
    directory = OUT / route
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "index.html").write_text(html.replace("@/", prefix))


def cards(studies):
    return (
        '<div class="cards">'
        + "".join(
            f"""
    <article class="card {s["color"]}"><img src="@/assets/{s["icon"]}.png" width="62" height="60" alt="">
    <span class="tag">{s["category"].upper()}</span><h3><a href="@/{link(s)}">{e(s["title"])}</a></h3>
    <p>{e(s["summary"])}</p></article>"""
            for s in studies
        )
        + "</div>"
    )


def heading(label, title, description):
    return f'<div class="heading"><p class="eyebrow">{label}</p><h1>{e(title)}</h1><p>{e(description)}</p></div>'


def rows(studies, field="summary"):
    return "".join(
        f"""<a class="row" href="@/{link(s)}"><span class="eyebrow">{s["id"]} / {s["track"]}</span>
    <strong>{e(s["title"])} →</strong><span>{e(s[field])}</span>
    <small>{s["lifecycle"]} · {s["status"]}{" (model)" if s["status"] == "Mechanically proven" else ""}</small></a>"""
        for s in studies
    )


NOTE_LINK = '<a class="row" href="@/papers/forecasting/"><span class="eyebrow">Research note · 27 December 2026</span><strong>When one more question saves a test →</strong><span>What 20 forecasts can tell us about the cost of a new question.</span></a>'


def record(path, label):
    dest = OUT / "records" / (path + ".txt")
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / path, dest)
    return f'<a href="@/records/{path}.txt">{e(label)}</a>'


REPAIR_LINK = '<a class="row" href="@/papers/controlled-repair/"><span class="eyebrow">Research note · 30 December 2026</span><strong>Can we repair a neural network without breaking what already works? →</strong><span>One edit fixed all 15 errors and spoiled all ten correct answers.</span></a>'


def repair_note():
    title, date, *paragraphs = (
        (ROOT / "docs/controlled.md").read_text().strip().split("\n\n")
    )
    title = title.removeprefix("# ")
    description = "Six bounded searches show why it matters where a change is made."
    body = heading(e(date), title, description) + '<div class="paper">'
    for text in paragraphs:
        body += (
            f"<h2>{e(text[3:])}</h2>" if text.startswith("## ") else f"<p>{e(text)}</p>"
        )
    body += f'<h2>Records and replay</h2><p>In the <a href="{LAB}">lab repository</a>, run <code>nix develop</code> and <code>make controlled-proofs</code> to replay the searches and check the models.</p>'
    body += (
        "<p>"
        + " · ".join(
            record("controlled/" + name, label)
            for name, label in [
                ("contracts.json", "Contracts"),
                ("lock.json", "Input hashes"),
                ("evidence/manifest.json", "Manifest"),
                ("evidence/baseline.json", "Linked comparison"),
                ("evidence/mutations.json", "Controls"),
            ]
        )
        + "</p><ol>"
    )
    for case in json.loads((ROOT / "controlled/contracts.json").read_text())[
        "experiments"
    ]:
        folder = "controlled/evidence/" + case["id"] + "/"
        run = json.loads((ROOT / folder / "run.json").read_text())
        assert run["contract"] == case
        cert = run["certificate"]
        body += f"<li><strong>{e(case['title'])}</strong> · {cert['feasible']} of {cert['attempted']} valid<br>"
        body += (
            " · ".join(
                record(folder + name, label)
                for name, label in [
                    ("run.json", "Result"),
                    ("attempts.jsonl", "Candidates"),
                    ("points.csv", "Points"),
                    ("model.antt", "Model"),
                ]
            )
            + "</li>"
        )
    page(
        "papers/controlled-repair/",
        title,
        description,
        '<article class="sheet">' + body + "</ol></div></article>",
    )


def forecasting_note():
    from solver.forecast_summary import OUTPUT, report

    data = report()
    assert data == json.loads(OUTPUT.read_text())
    title, date, *paragraphs = (
        (ROOT / "docs/forecasting.md").read_text().strip().split("\n\n")
    )
    title = title.removeprefix("# ")
    description = "Using more distant rivals to break ties saved about one extra test per 26 targets in a replication."
    body = heading(e(date), title, description)
    body += '<div class="paper">'
    for text in paragraphs:
        if text.startswith("## "):
            body += f"<h2>{e(text[3:])}</h2>"
        else:
            body += f"<p>{e(text)}</p>"
    body += "<h2>Records and replay</h2><p>In the pinned Nix shell, run <code>make forecast-summary</code> to recompute the intervals. Each study can be replayed with its own Make target.</p>"

    body += (
        "<p>"
        + " · ".join(
            record(path, label)
            for path, label in [
                ("docs/forecasting.md", "Source note"),
                ("solver/forecast_summary.py", "Analysis"),
                ("docs/forecast-summary.json", "Interval data"),
            ]
        )
        + "</p>"
    )
    body += '<ul><li><a href="@/experiments/abstention/">Abstention study and records</a></li>'
    for name in ("disagreement", "holdout", "tiebreak", "replication", "blend"):
        files = [
            (f"docs/{name}.md", "Study"),
            (f"docs/{name}-protocol.md", "Protocol"),
            (f"solver/{name}-choices.json", "Choices"),
            (f"solver/{name}-results.json", "Results"),
            (f"solver/{name}.log", "Log"),
            (f"solver/{name}-frozen.sha256", "Manifest"),
            (f"solver/{name}_predict.py", "Predictor"),
            (f"solver/{name}_score.py", "Scorer"),
            (f"solver/{name}_audit.py", "Audit"),
        ]
        body += (
            f"<li><code>make {name}</code><br>"
            + " · ".join(record(path, label) for path, label in files)
            + "</li>"
        )
    body += "</ul></div>"
    page(
        "papers/forecasting/",
        title,
        description,
        '<article class="sheet">' + body + "</article>",
    )


def home():
    features = [
        ("formal", "Formal Methods", "Specify behavior, not just implementation."),
        (
            "verified",
            "Verified Experiments",
            "Mechanically checked proofs and evidence.",
        ),
        (
            "agent",
            "Agent Engineering",
            "AI-assisted development with explicit guarantees.",
        ),
        ("neural", "Neural Computation", "Exploring verifiable learned behavior."),
    ]
    band = "".join(
        f'<div><img width="55" height="55" src="@/assets/{icon}.png" alt=""><div><h2>{name}</h2><p>{copy}</p></div></div>'
        for icon, name, copy in features
    )
    studies = list(STUDIES.values())
    page(
        "",
        "Rattle Labs",
        LEAD,
        f"""
    <section class="hero"><div class="intro"><p class="eyebrow">MOIST RESEARCH</p>
    <h1>Rattle Labs</h1><p class="lead">{LEAD}</p>
    <div class="actions"><a class="button primary" href="@/experiments/">→ Explore Experiments</a>
    <a class="button" href="@/examples/">View Examples</a></div></div>
    {(SITE / "flag.svg").read_text()}</section>
    <section class="features" aria-label="Research areas">{band}</section>
    <section class="experiments"><div class="section-head"><div><p class="eyebrow">EXPERIMENTS</p>
    <h2>Current Experiments</h2></div><a href="@/experiments/">View All Experiments →</a></div>
    {cards(studies[:4])}</section>
    <section class="sheet"><h2>Network repair</h2>{REPAIR_LINK}
    <p class="eyebrow">FORECASTING SERIES</p>
    <h2>Is one more question worth asking?</h2>{NOTE_LINK}{rows(SERIES)}
    <h2>How many tests are enough?</h2>{rows(reversed([s for s in studies[4:] if s not in SERIES]))}
    <a class="button primary" href="@/examples/">Try the grid experiment →</a></section>""",
    )


def highlight(code):
    return re.sub(
        r"\b(pub|fn|return|def|for|in|if|else|while|let|mut|requires|ensures|u8|usize|\d+)\b",
        r"<b>\1</b>",
        e(code),
    )


def swap_figure():
    from solver.interval_swap import ADDED, REMOVED, p

    row = next(
        r
        for r in json.loads((ROOT / "solver/interval.json").read_text())
        if r["batch"] == "stress" and r["index"] == 0
    )
    tests = [p.GRID[i] for i in row["tests"]]
    log = (ROOT / "solver/interval-swap.log").read_text().splitlines()
    answers = [line for line in log if line.startswith("Removed ")]
    assert row["counterexample"]["point"] == list(ADDED)
    assert len(tests) == len(set(tests)) == 7 and REMOVED in tests
    options = ""
    for point, line in zip(tests, answers, strict=True):
        prefix = f"Removed {point} "
        assert line.startswith(prefix)
        if point == REMOVED:
            assert line == prefix + "17x17 passed"
            message = "Success. All seven tests together rule out every wrong answer through 17 × 17."
        else:
            gap = json.loads(line[len(prefix) :])
            message = f"Rival {gap['code']} slips through. At {tuple(gap['point'])} it gives {gap['rival']} instead of {gap['target']}."
        options += f'<option value="{tests.index(point)}" data-result="{e(message)}">Move {point}</option>'
    dots = ""
    for x, y in p.GRID[:49]:
        cx, cy = 130 + 32 * x, 130 - 32 * y
        if (x, y) in tests:
            dots += f'<circle data-test="{tests.index((x, y))}" cx="{cx}" cy="{cy}" r="9" fill="var(--green)"/>'
        elif (x, y) == ADDED:
            dots += f'<path d="M{cx} {cy - 12}l12 12-12 12-12-12z" fill="var(--yellow)" stroke="currentColor"/>'
        else:
            dots += f'<circle cx="{cx}" cy="{cy}" r="2" opacity=".5"/>'
    return f"""<h2>Find the blind spot</h2>
    <p>Two networks agree on every point inside the box. Expand the grid by one step and they disagree only at the diamond, (1, −3). The target says −2. Its rival says −3. We have to test that point.</p>
    <figure class="swap"><svg viewBox="0 0 260 260" role="img" aria-label="Seven original tests inside the central five by five square. The new test sits one step right and down from (0, −2)." fill="currentColor">
    <rect x="50" y="50" width="160" height="160" fill="none" stroke="currentColor" stroke-dasharray="4 4"/>{dots}</svg>
    <figcaption><strong>Which dot can we move?</strong>
    <div hidden><label>Replace one green test with the diamond
    <select><option value="">Choose a test</option>{options}</select></label>
    <output aria-live="polite">Try a move to see the search result.</output></div>
    <details><summary>Show the solution</summary>Move (0, −2) to (1, −3). Keep the other six tests.</details></figcaption></figure>"""


def comparison(study):
    """Read the same 48 archived outcomes that accompany the page."""
    from solver import abstain_score, net_score, switch_score

    choices, results = (
        json.loads((ROOT / file).read_text()) for file in study["artifacts"][3:5]
    )
    cases = list(zip(choices, results, strict=True))
    assert len(cases) == 48 and all(c["code"] == r["code"] for c, r in cases)
    if study["id"] == "RL-008":
        values = switch_score.panel(choices, results)[2:6]
        labels = ["Switch", "Group", "Pair", "Single"]
        unit = "Suites shortened"
        expected = ["17.82", "15.17", "15.95", "15.80"]
    elif study["id"] == "RL-009":
        values = [
            sum(net_score.expected(c, r, key) for c, r in cases)
            for key in ("sample", "pair", "switch", "single", "group")
        ]
        labels = ["Sampling", "Pair", "Switch", "Single", "Group"]
        unit = "Tests saved"
        expected = ["12.74", "10.48", "6.19", "6.19", "5.73"]
    else:
        a, b = (
            abstain_score.metrics(batch, "positive", False)
            for batch in (cases[:24], cases[24:])
        )
        values = [a[i] + b[i] for i in (2, 1, 3)]
        labels = ["Always ask", "Ask if positive", "Random subset"]
        unit = "Tests saved"
        expected = ["15.52", "11.80", "7.79"]
    assert [f"{float(v):.2f}" for v in values] == expected
    bars = "".join(
        f'<div><dt>{label}</dt><dd><i aria-hidden="true" style="width:{float(value) * 5:.3f}%"></i>{float(value):.2f}</dd></div>'
        for label, value in zip(labels, values, strict=True)
    )
    return f"""<figure class="comparison"><figcaption>{unit} across 48 targets</figcaption>
    <dl>{bars}</dl><p>Each method can give several questions its highest score. We average their outcomes for each network, then add those averages.</p></figure>"""


def detail(s):
    artifacts = ""
    for name in s["artifacts"]:
        source = (SITE if name.startswith("toolkit/") else ROOT) / name
        dest = OUT / "records" / (name + ".txt")
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
        artifacts += f'<li><a href="@/records/{name}.txt">{name}</a> <small>SHA256 {digest(dest)[:12]}</small></li>'
    first, last = s["lines"]
    code = (
        (OUT / "records" / (s["artifacts"][0] + ".txt"))
        .read_text()
        .splitlines()[first - 1 : last]
    )
    extra = swap_figure() if s["id"] == "RL-007" else ""
    if s in SERIES:
        extra = comparison(s)
    if s["id"] == "RL-005":
        extra = '<p><a href="https://arxiv.org/abs/1502.04340">Zamaraeva, Example 5 ↗</a> · <a href="@/examples/">Play the grid →</a></p>'
    source = s.get("source", LAB)
    version = s.get("revision", "Lab snapshot · see file hashes below")
    scope = " · model only" if s["status"] == "Mechanically proven" else ""
    body = heading(s["id"] + " / " + s["track"], s["title"], s["question"])
    body += f"""<div class="paper"><p class="stamp">{s["lifecycle"]} · {s["status"]}{scope}</p>
    <h2>Contract</h2><p>{e(s["contract"])}</p>{extra}
    <h2>Implementation</h2><p>{e(s["implementation"])}</p>
    <pre><code>{highlight(chr(10).join(code))}</code></pre>
    <h2>Evidence</h2><p>{e(s["result"])}</p><ul>{artifacts}</ul>
    <h2>What we trust</h2><p>{e(s["assumptions"])}</p>
    <h2>Limits</h2><p>{e(s["limits"])}</p>
    <h2>Reproduce the check</h2><p>From the <a href="{source}">{source.split("/")[-1]} repository</a> on x86-64 Linux, use the pinned Nix shell. Match the local files to the linked records first.</p>
    <pre class="commands"><code>nix develop {s.get("shell", ".")} -c bash -ec '{e(s["command"])}'</code></pre>
{"<p>Executable comparisons require a separate compiler bootstrap. See the linked toolchain instructions before running <code>make compare</code>.</p>" if "docs/toolchain.md" in s["artifacts"] else ""}
    <p class="meta">{version}<br>Rattle / AnTT {REV}<br>Reviewed {DATA["reviewed"]}</p>
    <h2>Related experiments</h2>{rows(STUDIES[i] for i in s["related"])}</div>"""
    page(
        link(s),
        s["title"],
        s["summary"],
        '<article class="sheet">' + body + "</article>",
    )


def examples():
    data = json.loads((ROOT / threshold.DATA).read_text())
    patterns = sorted(
        {a & b for a, b in combinations_with_replacement(threshold.inequalities(), 2)}
    )
    masks = [
        threshold.mask(map(tuple, points))
        for points in [data["target"], data["essential"], *data["minimal"]]
    ]
    target, required, left, right = masks

    def count(selection):
        return sum((p ^ target) & selection == 0 for p in patterns)

    assert [count(m) for m in (0, required, left, right)] == [1620, 13, 1, 1]
    board = f"""<div id="puzzle" hidden data-patterns="{json.dumps(patterns)}" data-target="{target}" >
    <div class="grid"></div><div><output aria-live="polite"></output><p>Reveal or hide a dot. Each answer rules out pictures that disagree.</p>
    <button data-set="{required}">Show six</button> <button data-set="{left}">Add seventh</button> <button data-set="0">Reset</button></div></div>"""
    return f"""<h2>Can you force one picture?</h2><p>Imagine 1,620 possible pictures on sixteen dots. Each is drawn by overlapping two half-planes. A dot inside both gets a 1. Every other dot gets a 0.</p>
    {board}<p>Six dots have to be revealed. Even then, 13 pictures fit. Try either middle dot in the top row as your seventh. Only the target remains.</p>
    <p><a href="@/experiments/seven-tests/">Read the reproduction and inspect the data →</a></p>
    <h2>Run the source examples</h2><p>In the <a href="{LAB}">rattle-lab</a> checkout, compare the search and patch with their references. These commands test behavior. The linked records include separate proof instructions.</p>
    <pre class="commands"><code>nix develop -c python3 scripts/lab.py test search
nix develop -c python3 scripts/lab.py test patch</code></pre>{rows([STUDIES["RL-002"], STUDIES["RL-003"]])}"""


def display_fonts():
    configured = os.environ.get("TURBEAU_ZIP")
    archive = (
        Path(configured).expanduser()
        if configured
        else ROOT.parent / "fonts/Turbeau.zip"
    )
    if not configured and not archive.exists():
        print("Turbeau archive unavailable. Using Tomorrow.")
        return ""
    faces = []
    with ZipFile(archive) as fonts:
        for style, weight in (("Semibold", 600), ("Bold", 700)):
            name = f"Turbeau-{style}.woff2"
            data = fonts.read(f"Turbeau/{name}")
            if not data.startswith(b"wOF2"):
                raise ValueError(f"Invalid WOFF2 file: {name}")
            (OUT / "assets" / name).write_bytes(data)
            faces.append(
                f"@font-face {{ font-family: Turbeau; src: url(assets/{name}) format('woff2'); "
                f"font-weight: {weight}; font-display: swap; "
                f"size-adjust: {90 if weight == 700 else 100}%; }}\n"
            )
    print("Using Turbeau Bold and Semibold")
    return "".join(faces)


def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(SITE / "assets", OUT / "assets")
    (OUT / "style.css").write_text(display_fonts() + (SITE / "style.css").read_text())
    for name in ("lab.js", "theme.js"):
        shutil.copyfile(SITE / name, OUT / name)
    home()
    for s in STUDIES.values():
        detail(s)
    repair_note()
    forecasting_note()
    pages = [
        (
            "Experiments",
            "Follow a claim from its original question to the evidence and the limits of the result.",
            rows(SERIES) + rows(s for s in STUDIES.values() if s not in SERIES),
        ),
        (
            "Examples",
            "Try a finite experiment here or replay the source checks locally.",
            examples(),
        ),
        (
            "Notes",
            "Observations from the lab notebook, newest first.",
            f"{REPAIR_LINK}{NOTE_LINK}<h2>26 December 2026</h2>{rows([*SERIES, STUDIES['RL-007']], 'result')}<h2>25 December 2026</h2>{rows([STUDIES['RL-006'], STUDIES['RL-005']], 'result')}<h2>20 December 2026</h2>{rows([STUDIES['RL-003'], STUDIES['RL-002']], 'result')}",
        ),
        (
            "Papers",
            "Research notes, methods and evidence from Rattle Labs.",
            REPAIR_LINK + NOTE_LINK,
        ),
        (
            "About",
            "Proof first. Implementation second.",
            f"""<h2>What counts as evidence?</h2><p>First record what the original program does. Then write down what the replacement must guarantee. A test compares answers on chosen inputs. A proof checks a claim about a precise model. We also try to get a deliberately wrong claim past the checker.</p>
    <h2>Four research tracks</h2><p><strong>Rewrite</strong> captures behavior before migration. <strong>Verify</strong> asks which guarantees a checker can establish. <strong>Weight space</strong> studies how changing numbers in a network changes its answers. <strong>Engineering²</strong> studies the engineering process itself, including how people and agents repair failed proofs.</p>
    <h2>Reading the records</h2><p>Proposed work awaits a run. Tested results cover the stated cases. Mechanically proven refers only to the cited model property. Blocked work retains its unresolved obligation. Negative Result means the hypothesis failed its stated comparison.</p><p>Rattle is a research preview. A correct theorem can still describe the wrong program. We trust the toolchain and report compiler acceptance separately. These results offer no production security guarantee.</p><p>{DISCLOSURE} The flag is concept artwork.</p>""",
        ),
    ]
    for title, description, content in pages:
        page(
            title.lower() + "/",
            title,
            description,
            f'<section class="sheet">{heading("RATTLE LABS", title, description)}<div class="paper">{content}</div></section>',
        )
    files = {
        str(p.relative_to(OUT)): digest(p)
        for p in sorted(OUT.rglob("*"))
        if p.is_file()
    }
    manifest = OUT / "project.json"
    manifest.write_text(json.dumps({"version": 1, "files": files}, indent=2) + "\n")
    print(manifest, digest(manifest))


if __name__ == "__main__":
    build()
