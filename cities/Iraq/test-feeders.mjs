// Compare the rendered calculator with the independently generated Python ledgers.
import { chromium } from "playwright";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFile } from "node:fs/promises";
import { resolve } from "node:path";
import { pathToFileURL, fileURLToPath } from "node:url";
const folder =
  process.argv[2] || fileURLToPath(new URL("data/", import.meta.url));
const { trial, request } = JSON.parse(
  execFileSync(
    "python3",
    [
      "-c",
      `
import csv,json
def data(name):
    with open(name+".csv") as f:return list(csv.DictReader(f))
supply=data("supply")
terms={}
def key(x):return tuple(x[k] for k in ("network","roads","plan"))
for name in ("networks","openings","stages"):
    for x in data(name):
        if x.get("scenario",x["plan"])!=x["plan"] or int(x.get("headway",240))!=240 or float(x["rail_fare"])!=2:continue
        assert key(x) not in terms
        terms[key(x)]=[x[k] for k in ("paid_total","cover","irr","funded_screen")]
assert len(supply)==len(terms)==186
live=[dict(x,finance=terms[key(x)]) for x in supply if x["network"] not in ("First","Together")]
assert len(live)==170
opening, = [row for row in data("stages") if key(row)==("Order1","Return","Single")]
equity=float(opening["equity_m"])
initial=float(opening["initial_call_m"])
request=f"Phase 1 would need \${equity:,.1f}m in shareholder commitments including \${initial:,.1f}m for year one."
print(json.dumps(dict(trial=live,request=request)))
`,
    ],
    { cwd: folder, encoding: "utf8" },
  ),
);
const browser = await chromium.launch({
  executablePath: process.env.OSR_BROWSER_EXECUTABLE,
});
try {
  const page = await browser.newPage({
    viewport: { width: 1270, height: 958 },
    offline: true,
  });
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("request", (r) => {
    if (!/^(file|blob):/.test(r.url())) errors.push(r.url());
  });
  const field = (id) => page.locator("#" + id);
  await page.goto(
    pathToFileURL(resolve(folder, "Iraq_Feeder_Planner.html")).href,
  );
  await page.waitForFunction(
    () =>
      document.getElementById("status").hidden ||
      document.getElementById("status").textContent.startsWith("Could not"),
  );
  assert.ok(
    await field("status").isHidden(),
    await field("status").textContent(),
  );
  const screenshot = async (name) => {
    await page.evaluate(
      () =>
        new Promise((r) =>
          requestAnimationFrame(() => requestAnimationFrame(r)),
        ),
    );
    if (process.env.OSR_CHECK_SHOTS)
      await page.screenshot({
        path: resolve(process.env.OSR_CHECK_SHOTS, name + ".png"),
      });
    assert.equal(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= window.innerWidth,
      ),
      true,
      name,
    );
    const colours = await field("map").evaluate((c) => {
      let q = c.getContext("2d").getImageData(0, 0, c.width, c.height);
      return new Set(new Uint32Array(q.data.buffer)).size;
    });
    assert.ok(colours > 12, "Empty map " + name);
  };
  assert.equal(await field("network").inputValue(), "Order1");
  assert.equal(await field("roads").inputValue(), "Return");
  assert.equal(await field("scheme").inputValue(), "Single");
  const note = await field("financeNote").innerText();
  assert.ok(note.includes(request), note);
  await screenshot("feeders-wide");
  const seen = await page.evaluate((rows) => {
    const el = (id) => document.getElementById(id);
    function change(k, v) {
      const x = el(k);
      if (x.value === v) return;
      x.value = v;
      x.dispatchEvent(new Event("change", { bubbles: true }));
      if (x.value !== v) throw Error(k + " " + v);
    }
    return rows.map((x) => {
      change("network", x.network);
      change("roads", x.roads);
      change("scheme", x.plan);
      return [
        ...["served", "jobs", "extra", "gain", "account"].map(
          (id) => el(id).textContent,
        ),
        ...Array.from(
          el("finance").querySelectorAll("dd"),
          (e) => e.textContent,
        ),
      ];
    });
  }, trial);
  const int = (x) =>
    Number(x).toLocaleString("en-US", { maximumFractionDigits: 0 });
  const money = (x) =>
    (x < 0 ? "−" : "") +
    "$" +
    (Math.abs(x) < 0.1 ? int(Math.abs(x) * 1e6) : Math.abs(x).toFixed(2) + "m");
  const failures = [];
  for (const [i, x] of trial.entries()) {
    const [paid, cover, irr, screen] = x.finance;
    const expected = [
      x.active_sites + " / " + x.sites,
      x.duties,
      int(x.new_paid),
      money(x.contribution_m),
      "Published case",
      int(paid),
      Number(cover).toFixed(3) + "×",
      irr === "" ? "Unavailable" : (100 * Number(irr)).toFixed(2) + "%",
      screen === "True" ? "Within limits" : "Review",
    ];
    if (
      seen[i].some((v, j) => v !== expected[j]) ||
      seen[i].length !== expected.length
    )
      failures.push([x.network, x.plan, x.roads, seen[i], expected]);
  }
  assert.equal(failures.length, 0, JSON.stringify(failures.slice(0, 4)));
  assert.deepEqual(errors, []);
  console.log(
    "Matched all",
    seen.length,
    "operating plans and published financing results",
  );
  for (const survey of ["First", "Together"]) {
    assert.equal(await field("network").locator('option[value="' + survey + '"]').count(), 0);
  }
  await field("network").selectOption("Baghdad");
  await field("roads").selectOption("Return");
  await field("scheme").selectOption("Single");
  await field("fare").fill("1.75");
  assert.equal(await field("account").innerText(), "Custom calculation");
  await field("price").fill("150");
  assert.equal(await field("account").innerText(), "Custom calculation");
  assert.equal(await field("finance").innerText(), "");
  await field("cycle").fill("14");
  assert.ok(await field("download").isDisabled());
  assert.match(await field("problem").innerText(), /between/);
  await field("network").selectOption("Order1");
  assert.ok(await field("download").isDisabled());
  assert.ok((await field("station").inputValue()).length > 0);
  assert.match(await field("served").innerText(), /171/);
  assert.deepEqual(errors, []);
  await field("reset").click();
  await field("network").selectOption("Baghdad");
  await field("station").selectOption("T03-S10");
  await field("focus").click();
  await page.evaluate(() => window.scrollTo(0, 0));
  await screenshot("feeders-focus");
  assert.match(await field("route").innerText(), /km back/);
  for (const [id, ext] of [
    ["download", "geojson"],
    ["csv", "csv"],
  ]) {
    const next = page.waitForEvent("download");
    await field(id).click();
    const file = await next;
    assert.equal(file.suggestedFilename(), "Baghdad-Return-Outer." + ext);
    const content = await readFile(await file.path(), "utf8");
    if (ext === "csv") assert.equal(content.trim().split("\n").length, 6);
    else {
      const rows = JSON.parse(content).features;
      const out = rows.filter((r) => r.properties.direction === "outward");
      assert.equal(out.length * 2, rows.length);
      assert.equal(
        out.reduce((n, r) => n + r.properties.duties, 0),
        291,
      );
      assert.ok(rows.every((r) => !r.properties.verified));
    }
    await file.delete();
  }
  await field("fit").click();
  await field("in").click();
  await field("out").click();
  await field("map").press("ArrowUp");
  await field("network").selectOption("Mid-Euphrates");
  await page.evaluate(() => window.scrollTo(0, 0));
  for (const width of [1270, 768, 390, 320]) {
    await page.setViewportSize({ width, height: 945 });
    await screenshot("feeders-" + width);
    assert.doesNotMatch(await field("app").innerText(), /NaN|undefined|null/);
  }
  assert.deepEqual(errors, []);
  console.log(
    "Checked local map, input limits, discounts, exports and narrow screens",
  );
} finally {
  await browser.close();
}
