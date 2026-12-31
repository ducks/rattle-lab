"""Check every page and dependency without requiring a browser or network."""

import json
import re
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path

import tomllib

ROOT = Path("target/site/rattle").resolve()
manifest = json.loads((ROOT / "project.json").read_text())
urls = set()
titles = set()
descriptions = set()


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.links = []
        self.meta = {}

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        attrs = dict(attrs)
        if tag == "meta" and "content" in attrs:
            self.meta[attrs.get("property", attrs.get("name"))] = attrs["content"]
        if tag == "img":
            assert {"width", "height", "alt"} <= attrs.keys()
        if attrs.get("rel") == "canonical":
            urls.add(attrs["href"])
        for field in ("href", "src"):
            if field in attrs:
                self.links.append(attrs[field])


for name, digest in manifest["files"].items():
    file = ROOT / name
    assert sha256(file.read_bytes()).hexdigest() == digest
    if file.suffix == ".css":
        for asset in re.findall(r'url\(["\']?([^"\')]+)', file.read_text()):
            assert asset in manifest["files"], asset
    if file.suffix != ".html":
        continue
    parser = Page()
    parser.feed(file.read_text())
    for tag in ("h1", "title", "main", "header", "footer", "nav"):
        assert parser.tags.count(tag) == 1, (name, tag)
    assert parser.meta[
        "og:url"
    ] == "https://research.getmoist.dev/rattle/" + name.removesuffix("index.html")
    titles.add(parser.meta["og:title"])
    descriptions.add(parser.meta["description"])
    for href in parser.links:
        if href.startswith("https://") or href == "#main":
            continue
        assert not href.startswith("/")
        dest = (file.parent / href).resolve()
        if dest != ROOT.parent:
            assert (
                dest.is_relative_to(ROOT)
                and (dest / "index.html" if dest.is_dir() else dest).is_file()
            ), (name, href)

studies = tomllib.loads(Path("site/catalog.toml").read_text())["study"]
assert len(urls) == len(titles) == len(descriptions) == len(studies) + 8
assert len({s["id"] for s in studies}) == len(studies)
for study in studies:
    assert study["status"] in {"Proposed", "Tested", "Mechanically proven", "Blocked"}
    if study["status"] == "Mechanically proven":
        for artifact in ("Property.antt", "checker.log", "Reject.antt"):
            assert any(a.endswith(artifact) for a in study["artifacts"])
        assert "prove" in study["command"]
print(len(urls), "pages checked,", len(manifest["files"]), "files hashed")

series = [s for s in studies if s["id"] in {"RL-008", "RL-009", "RL-010"}]
assert len(series) == 3
for route in ("", "experiments", "notes"):
    markup = (ROOT / route / "index.html").read_text()
    assert "Negative Result" in markup
    for s in series:
        assert markup.count(f'experiments/{s["slug"]}/"') == 1
for s in series:
    markup = (ROOT / "experiments" / s["slug"] / "index.html").read_text()
    assert '<figure class="comparison">' in markup
    if s["id"] == "RL-010":
        assert '<p class="stamp">Negative Result · Tested</p>' in markup

for route in ("", "notes", "papers"):
    assert "papers/forecasting/" in (ROOT / route / "index.html").read_text()
article = (ROOT / "papers/forecasting/index.html").read_text()
for name in ("tiebreak", "replication", "blend"):
    assert f"{name}-results.json.txt" in article
stats = json.loads(Path("docs/forecast-summary.json").read_text())
for row in stats.values():
    values = [row["change_per_target"], *row["bootstrap_95"]]
    m, lo, hi = [f"{v:+.3f}".replace("-", "−") for v in values]
    assert f"{m} [{lo}, {hi}]" in article

for route in ("", "notes", "papers"):
    assert "papers/controlled-repair/" in (ROOT / route / "index.html").read_text()
repair = (ROOT / "papers/controlled-repair/index.html").read_text()
for i in range(1, 7):
    for name in ("run.json", "attempts.jsonl", "points.csv", "model.antt"):
        path = f"controlled/evidence/CP-{i:03}/{name}"
        assert path + ".txt" in repair
        assert (ROOT / "records" / (path + ".txt")).read_bytes() == Path(
            path
        ).read_bytes()
