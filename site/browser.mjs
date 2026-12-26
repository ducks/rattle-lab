import { createRequire } from "node:module";
import { spawn } from "node:child_process";
import { once } from "node:events";
import assert from "node:assert/strict";
import fs from "node:fs";
const require = createRequire(
  process.env.PLAYWRIGHT_ROOT
    ? process.env.PLAYWRIGHT_ROOT + "/package.json"
    : import.meta.url,
);
const { chromium } = require("playwright");
const { default: AxeBuilder } = require("@axe-core/playwright");
async function checkDisplayFonts(page) {
  const session = await page.context().newCDPSession(page);
  await session.send("DOM.enable");
  await session.send("CSS.enable");
  const { root } = await session.send("DOM.getDocument");
  for (const [selector, expected] of [
    [".brand", "Turbeau-Semibold"],
    ["h1", "Turbeau-Bold"],
    [".flag-name", "Turbeau-Bold"],
    [".flag-type g text", "IBMPlexMono-Regular"],
    [".section-head h2", "Turbeau-Semibold"],
  ]) {
    const { nodeId } = await session.send("DOM.querySelector", {
      nodeId: root.nodeId,
      selector,
    });
    const { fonts } = await session.send("CSS.getPlatformFontsForNode", {
      nodeId,
    });
    assert.deepEqual(
      fonts.map((font) => font.postScriptName),
      [expected],
      selector,
    );
  }
  await session.detach();
}

const server = spawn(
  "python3",
  ["-u", "-m", "http.server", "0", "--bind", "127.0.0.1", "-d", "target/site"],
  { stdio: ["ignore", "pipe", "ignore"] },
);
let browser;
try {
  const port = String((await once(server.stdout, "data"))[0]).match(
    /port (\d+)/,
  )[1];
  const baseURL = "http://127.0.0.1:" + port + "/rattle/";
  browser = await chromium.launch();
  const context = await browser.newContext({
    baseURL,
    reducedMotion: "reduce",
  });
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  const p = await context.newPage();
  const errors = [];
  p.setDefaultTimeout(5000);
  p.on("pageerror", (err) => errors.push(err.message));
  p.on("response", (r) => {
    if (!r.ok() && r.status() !== 304) errors.push([r.status(), r.url()]);
  });
  const routes = Object.keys(
    JSON.parse(fs.readFileSync("target/site/rattle/project.json")).files,
  )
    .filter((x) => x.endsWith("index.html"))
    .map((x) => x.replace(/index.html$/, ""));
  for (const colorScheme of ["light", "dark"]) {
    await p.emulateMedia({ colorScheme });
    const prefix = colorScheme === "dark" ? "dark-" : "";
    for (const [width, height] of [
      [1536, 1024],
      [1280, 800],
      [768, 1024],
      [390, 844],
      [360, 800],
      [320, 660],
    ]) {
      await p.setViewportSize({ width, height });
      for (const route of routes) {
        await p.goto(baseURL + route);
        await p.evaluate(() => document.fonts.ready);
        assert(
          await p.evaluate(
            () =>
              document.documentElement.scrollWidth <= innerWidth &&
              Array.from(document.images).every((i) => i.naturalWidth > 0),
          ),
          width + " overflow or image failure in " + route,
        );
        if (width === 1536 || width === 360) {
          const { violations } = await new AxeBuilder({ page: p })
            .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
            .analyze();
          for (const v of violations)
            errors.push([route, width, v.id, v.nodes.map((n) => n.target)]);
        }
        if (!route) {
          if (fs.existsSync("target/site/rattle/assets/Turbeau-Bold.woff2")) {
            await checkDisplayFonts(p);
          }
          await p.screenshot({
            path: "target/screens/" + prefix + "home-" + width + ".png",
          });
          if (width === 1536)
            console.log(
              await p.evaluate(() => [
                Array.from(document.fonts)
                  .filter((f) => f.status === "loaded")
                  .map((f) => f.family),
                ...[
                  "header",
                  "h1",
                  ".actions",
                  ".features",
                  ".experiments",
                  ".card",
                ].map((x) => {
                  const {
                    x: left,
                    y,
                    width,
                    height,
                  } = document.querySelector(x).getBoundingClientRect();
                  return [x, ...[left, y, width, height].map(Math.round)];
                }),
              ]),
            );
        }
        if (!route || width === 1536 || width === 390)
          await p.screenshot({
            path:
              "target/screens/" +
              prefix +
              (route.replaceAll("/", "-") || "home-") +
              width +
              "-full.png",
            fullPage: true,
          });
      }
    }
  }
  await p.goto(baseURL);
  await p.goto(baseURL + "experiments/one-swap/");
  for (let i = 0; i < 7; i++) {
    await p.selectOption(".swap select", String(i));
    assert.equal(await p.locator(".swap .removed").count(), 1);
    assert.match(
      await p.locator(".swap output").innerText(),
      i === 4 ? /^Success/ : /^Rival/,
    );
  }
  await p.goto(baseURL);
  const toggle = p.getByRole("button", { name: "Dark mode" });
  assert.equal(await toggle.getAttribute("aria-pressed"), "true");
  await toggle.focus();
  await p.keyboard.press("Space");
  await p.goto(baseURL + "experiments/binary-search/");
  assert.equal(await toggle.getAttribute("aria-pressed"), "false");
  assert.equal(
    await p.evaluate(() => getComputedStyle(document.body).backgroundColor),
    "rgb(250, 246, 237)",
  );
  await toggle.click();
  await p.emulateMedia({ colorScheme: "light" });
  await p.goto(baseURL);
  assert.equal(
    await p.evaluate(() => getComputedStyle(document.body).backgroundColor),
    "rgb(11, 23, 21)",
  );
  await p.keyboard.press("Tab");
  assert.equal(
    await p.evaluate(() => document.activeElement.className),
    "skip",
  );
  await p.keyboard.press("Enter");
  assert.equal(new URL(p.url()).hash, "#main");
  await p.goto(baseURL + "examples/");
  await p.getByText("Copy commands").click();
  await p.getByText("Copied", { exact: true }).waitFor();
  assert.equal(
    await p.evaluate(() => navigator.clipboard.readText()),
    await p.locator(".commands").textContent(),
  );
  for (const [name, count] of [
    ["Show six", "13 pictures fit"],
    ["Add seventh", "1 picture fits"],
    ["Reset", "1,620 pictures fit"],
  ]) {
    await p.getByText(name, { exact: true }).click();
    assert.equal(await p.locator("output").textContent(), count);
  }
  await p.getByText("Show six").click();
  await p.locator(".grid button").nth(2).click();
  assert.equal(await p.locator("output").textContent(), "1 picture fits");
  const plain = await browser.newPage({
    javaScriptEnabled: false,
    colorScheme: "dark",
    viewport: { width: 390, height: 844 },
  });
  for (const route of routes) {
    await plain.goto(baseURL + route);
    assert.equal(
      await plain.evaluate(
        () => getComputedStyle(document.body).backgroundColor,
      ),
      "rgb(11, 23, 21)",
    );
    await plain.evaluate(() => {
      const els = Array.from(document.querySelectorAll("h1,h2,h3,p,a,button"));
      const sizes = els.map((el) => parseFloat(getComputedStyle(el).fontSize));
      els.forEach((el, i) => (el.style.fontSize = sizes[i] * 2 + "px"));
    });
    assert(await plain.locator("h1").isVisible());
    assert(
      await plain.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
      route + " enlarged",
    );
  }
  assert.deepEqual(errors, []);
  console.log(
    routes.length,
    "routes passed in both themes at six widths with keyboard, grid, axe and no-script checks",
  );
} finally {
  await browser?.close();
  server.kill();
}
