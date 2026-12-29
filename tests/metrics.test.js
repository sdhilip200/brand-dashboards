const test = require("node:test");
const assert = require("node:assert/strict");
const M = require("../skill/brand-dashboards/template/metrics.js");

const revenue = { type: "sum", field: "revenue", format: "currency", good: "up" };
const margin = { type: "ratio", num: "profit", den: "revenue", format: "percent", good: "up" };
const brand = (locale, currency) => ({ locale, currency });
const plain = s => s.replace(/[\u00a0\u202f]/g, " ").replace(/[\u200e\u200f]/g, "");

test("a ratio is worked out from its parts, not averaged", () => {
  const rows = [{ profit: 10, revenue: 100 }, { profit: 90, revenue: 300 }];
  assert.equal(M.value(margin, rows), 0.25);
});

test("zero denominators and missing values have no value", () => {
  assert.equal(M.value(margin, [{ profit: 5, revenue: 0 }]), null);
  assert.equal(M.value(revenue, [{ revenue: null }, {}]), null);
  assert.equal(M.value(revenue, []), null);
  for (const v of [null, undefined, NaN, Infinity]) assert.equal(M.format(v, revenue, brand("en-US", "USD")), "–");
});

test("where limits a metric to matching rows", () => {
  const rows = [{ revenue: 1, currency: "INR" }, { revenue: 5, currency: "USD" }];
  assert.equal(M.value({ ...revenue, where: { currency: "INR" } }, rows), 1);
});

test("filters keep matching rows only", () => {
  const rows = [{ region: "North" }, { region: "South" }];
  assert.deepEqual(M.applyFilters(rows, { region: "South" }), [rows[1]]);
  assert.deepEqual(M.applyFilters(rows, {}), rows);
});

test("no change is shown without a usable previous value", () => {
  assert.equal(M.change(5, null, revenue, "en-US"), null);
  assert.equal(M.change(5, 0, revenue, "en-US"), null);
  assert.equal(M.change(null, 5, revenue, "en-US"), null);
});

test("change shows direction and whether it is good", () => {
  assert.deepEqual(M.change(110, 100, revenue, "en-US"), { text: "+10.0%", direction: "up", tone: "good", amount: 10 });
  assert.deepEqual(M.change(90, 100, { ...revenue, good: "down" }, "en-US"), { text: "-10.0%", direction: "down", tone: "good", amount: -10 });
  assert.deepEqual(M.change(90, 100, revenue, "en-US"), { text: "-10.0%", direction: "down", tone: "bad", amount: -10 });
  assert.equal(M.change(90, 100, { ...revenue, good: "neutral" }, "en-US").tone, "neutral");
  assert.deepEqual(M.change(100.001, 100, revenue, "en-US"), { text: "0.0%", direction: "flat", tone: "neutral", amount: 0 });
});

test("percentages change in percentage points, other ratios in percent", () => {
  assert.equal(M.change(0.25, 0.2, margin, "en-US").text, "+5.0 pp");
  assert.equal(M.change(60, 50, { ...margin, format: "currency" }, "en-US").text, "+20.0%");
  assert.equal(M.change(0.02, 0, margin, "en-US").text, "+2.0 pp");
});

test("any currency is written the local way", () => {
  const f = (v, locale, currency) => plain(M.format(v, revenue, brand(locale, currency)));
  assert.equal(f(1250000, "en-US", "USD"), "$1,250,000");
  assert.equal(f(1250000, "en-IN", "INR"), "₹12,50,000");
  assert.equal(f(1250000, "ja-JP", "JPY"), "￥1,250,000");
  assert.equal(f(1.5, "en-KW", "KWD"), "KWD 1.500");
  assert.equal(f(1250.5, "de-DE", "EUR"), "1.250,50 €");
  assert.equal(f(1250, "en-AE", "AED"), "AED 1,250");
});

test("a metric's own currency wins over the brand's", () => {
  assert.equal(M.format(5, { ...revenue, currency: "GBP" }, brand("en-US", "USD")), "£5");
});

test("large numbers shorten the local way", () => {
  assert.equal(M.format(1250000, revenue, brand("en-IN", "INR"), true), "₹12.5L");
  assert.equal(M.format(25000000, revenue, brand("en-IN", "INR"), true), "₹2.5Cr");
  assert.equal(M.format(1250000, revenue, brand("en-US", "USD"), true), "$1.3M".replace("1.3", "1.25"));
  assert.equal(M.format(950, revenue, brand("en-US", "USD"), true), "$950");
});

test("groups keep data order, and put dates and numbers in order", () => {
  assert.deepEqual(M.groups([{ m: "Jan" }, { m: "Feb" }, { m: "Jan" }], "m"), ["Jan", "Feb"]);
  assert.deepEqual(M.groups([{ m: "2026-02" }, { m: "2025-12" }], "m"), ["2025-12", "2026-02"]);
  assert.deepEqual(M.groups([{ m: 10 }, { m: 9 }], "m"), [9, 10]);
});

test("choosing one period compares it with the matching previous one", () => {
  const spec = { period: { field: "m", current: ["2026-01", "2026-02"], previous: ["2025-01", "2025-02"] } };
  assert.deepEqual(M.periods(spec, {}), { current: ["2026-01", "2026-02"], previous: ["2025-01", "2025-02"] });
  assert.deepEqual(M.periods(spec, { m: "2026-02" }), { current: ["2026-02"], previous: ["2025-02"] });
  assert.equal(M.periods({}, {}), null);
});

test("lakh and crore are for South Asian currencies only", () => {
  const euro = { ...revenue, currency: "EUR" };
  assert.equal(M.format(167471, euro, brand("en-IN", "INR"), true), "€167.47K");
  assert.equal(M.format(167471, euro, brand("en-IN", "INR")), "€167,471");
});

test("a blank matches a row where the column is missing", () => {
  assert.equal(M.applyFilters([{ a: 1 }], { region: null }).length, 1);
});

test("where takes a list", () => {
  const rows = [{ revenue: 1, r: "N" }, { revenue: 2, r: "S" }, { revenue: 4, r: "E" }];
  assert.equal(M.value({ ...revenue, where: { r: ["N", "S"] } }, rows), 3);
});

test("blanks go last and dates stay in order", () => {
  assert.deepEqual(M.groups([{ m: "2026-11" }, { m: "2026-09" }, { m: null }, { m: "2026-10" }], "m"), ["2026-09", "2026-10", "2026-11", null]);
});

test("a missing previous period is allowed", () => {
  assert.deepEqual(M.periods({ period: { field: "m", current: ["a"], previous: null } }, {}), { current: ["a"], previous: [] });
});
