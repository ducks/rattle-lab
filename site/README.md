# Rattle Labs

The static project lives at /rattle/ inside Moist Research. Build from the
rattle-lab root. Python 3.12+ and Make are sufficient for the project build.
The lab flake pins both on x86-64 Linux.

```sh
nix develop
make site-build
make site-test
make site-preview
```

Open http://127.0.0.1:8080/rattle/ for the project alone. The parent links
point to https://research.getmoist.dev/ on both hosts. All catalog
and navigation links work without JavaScript. JavaScript adds copying
and the sixteen-dot and test repair exercises. The site follows the browser’s light or dark
setting until you use the header switch. This saves the choice in local
storage under rattle-labs-theme. Without scripts, the system theme still
applies. No tracking or external runtime assets.

## Archive preview and release

Keep the moist-research checkout alongside rattle-lab. Use its Nix shell
for Zola, then run these commands from the lab root.

```sh
nix develop ../moist-research -c make site-archive
python3 -m http.server 8789 --bind 127.0.0.1 -d target/site-archive
```

The combined preview uses a temporary copy of the parent and its existing
scripts/projects.py importer. Visit /research/ → EXP-010 → Project website.
This preview stages Rattle locally and skips other external projects.

The standalone release directory is target/site/rattle. Its project.json
lists the SHA-256 digest of each file. Production uses the gh-pages branch
of ducks/rattle-lab, with public/ containing the reviewed output except
for the two Turbeau fonts. The Pages workflow restores those from the
github-pages environment secrets TURBEAU_BOLD and TURBEAU_SEMIBOLD
(base64 WOFF2), then checks every digest before deployment.

For an approved update, run make site-test and the browser checks. In a
clean gh-pages worktree sync the generated contents to public/ excluding
Turbeau-*.woff2. Review changes before committing. Pushing that branch
deploys https://ducks.github.io/rattle-lab/ independently of main.

Compare the served project.json with the local copy. Update only the
rattle digest in moist-research/data/projects.toml to the SHA-256 of
that manifest. Run make site-archive and the parent checks. After pushing
the archive update, run its manual Pages workflow. Verify EXP-010 and
https://research.getmoist.dev/rattle/ after deployment. Canonicals point
to this combined site.

## Editing and evidence

catalog.toml supplies the home cards, catalog, related links and detail
records. The first four entries appear on the landing page. The question
states the hypothesis, the contract states the guarantee and result records
the observation. Each snippet uses inclusive line numbers in the first
artifact. Review these ranges whenever sources change. The build copies
the local evidence as plain text, with digest prefixes on the
detail pages. Review logs for private paths before publishing.

* RL-001 uses MIT-licensed snapshots from ducks/rewrite-in-rattle at
  2a0c2486f2c4407f95af928612327394fdd66713. The historical compiler log
  reports a dirty tree. Its local home directory is redacted. The revision identifies the archived files.
* RL-002 through RL-004 use examples/search, examples/patch, docs/repair.md
  and the lab toolchain instructions. Mechanical status is scoped to the
  stated AnTT model. Compiler and executable results are historical records.
* RL-005 reproduces Zamaraeva’s Example 5 using solver/threshold.py and its
  fixture. Every build recomputes the possible pictures and checks both
  seven-label solutions. The geometric argument remains separate.
* RL-006 reports a failed predictor and a selective follow-up from
  docs/plateau.md and solver/plateau.log.
* RL-007 replays the seven moves from solver/interval-swap.log against the
  stored test coordinates. The site displays the archived counterexamples.
* RL-008 through RL-010 form the forecasting series. Each record lists
  the frozen choices and results as its fourth and fifth artifacts.
  The build recomputes the chart from those records and checks the
  published values. The Negative Result label on RL-010 describes the
  predeclared hypothesis. Its evidence status remains Tested.

The website build alone does not run the original sweeps or proofs.

The routes include /rattle/, experiments/, examples/, notes/, papers/ and
about/ beneath that root. Experiment slugs are rewrite-in-rattle,
binary-search, weight-patches, proof-first-engineering, seven-tests,
last-change, one-swap, switch-forecast, net-savings and abstention. Notes use the dates of the source records. Only the parent
archive generates publication feeds.

## Checks and design

Use the parent's locked Playwright, axe and Prettier dependencies. After
npm ci and npx playwright install chromium in moist-research, run from here

```sh
PLAYWRIGHT_ROOT="$(realpath ../moist-research)" make site-browser
../moist-research/node_modules/.bin/prettier --check site/*.css site/*.js site/*.mjs
ruff format --isolated --check site/*.py
ruff check --isolated site/*.py
```

The browser check writes both themes to target/screens/ with a dark- prefix
for dark captures. It exercises all routes at
1536, 1280, 768, 390, 360 and 320 pixels, including two axe passes,
keyboard skip navigation, copying, both solutions and a no-script text
enlargement check. Compare home-1536.png with reference/approved.png
from Rattle-Labs-Assets.zip. At 1536 the masthead ends at 81, the CTA
starts at 408, the band spans 516–660 and the first card spans 804–990.

The supplied archive was checked with sha256sum -c SHA256SUMS. The icons,
and lockup come from that bundle. The social preview is a light-theme capture of the flag. The homepage inlines
site/flag.svg so the banner can use the page fonts and theme colors.
The flag is a curved path. The waves use three nested halftone
patterns. Edit the two text elements to change the lettering.
When opened separately, the SVG relies on locally installed fonts.
The build reads the purchased Turbeau Bold and Semibold WOFF2 files
from ~/dev/fonts/Turbeau.zip or the path in TURBEAU_ZIP. Only those two
faces go into the generated site. Keep the ZIP and extracted binaries
out of Git. Set TURBEAU_ZIP explicitly on release builders to fail if it
is missing. Without a configured or adjacent archive, the open build
uses Tomorrow and produces a different manifest digest. Turbeau has
uppercase letterforms and the bold face is sized to fit phone widths.
Tomorrow 700 and
IBM Plex Sans 400/700 are Latin WOFF2 files from the corresponding
@fontsource packages at 6.0.0. IBM Plex Mono comes from the parent archive.
The OFL notices travel with the fonts.

The research note at /rattle/papers/forecasting/ renders the heading
and paragraph blocks in docs/forecasting.md. The build recalculates
the target bootstrap intervals from the recorded choices and outcomes.
Keep the study files selected in forecasting_note() public-safe.
