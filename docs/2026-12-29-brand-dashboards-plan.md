# Brand Dashboards Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** An open-source skill that turns any data source into a dashboard in the company's own fixed brand template.

**Architecture:** The model writes two small files, `spec.json` (what to show) and `data.json` (summarised rows). `build.py` checks them and fills a fixed template to make one HTML file. `make_brand.py` puts a company's logo, colours and formats into a copy of the skill and zips it.

**Tech Stack:** Python 3.9+ standard library, plain JavaScript, Apache ECharts 5.5.1 (bundled), pytest and Node's test runner for development only.

**Spec:** `docs/2026-12-29-brand-dashboards-design.md`

## Global Constraints

- Scripts use the Python standard library only. Dashboards make no network requests.
- Any ISO 4217 currency and any BCP 47 locale, formatted with `Intl.NumberFormat`. Different currencies are never added together.
- No limit on the number of KPIs, metrics, charts, sections, filters or tables. Advice is a warning, never an error.
- Errors only for: totals that don't match, invalid settings, unsafe content.
- Good and bad are never shown by colour alone: always an arrow and a sign.
- Made-up data only, labelled "Sample data". No client names. No credentials requested, stored or logged.
- Skill `name`: lowercase, digits and hyphens, at most 64 characters, without "claude" or "anthropic". `description`: at most 1,024 characters.
- Licence MIT; ECharts' Apache 2.0 licence and notice are included.
- Nothing is pushed or posted publicly without the owner's approval.

## Review Focus

1. Missing values or a zero denominator: show "–", never `NaN`, `Infinity` or 0. (Task 3)
2. Filters that match no rows: show "No data for this selection". (Task 4)
3. Text from data containing `</script>` or HTML: shown as text, never run. (Task 2)
4. A pale or very dark brand colour, such as `#FFE600`: text on it stays readable. (Task 1)
5. No previous period, or a previous value of zero: hide the change, don't show +100%. (Task 3)

## Shared formats

`brand.json`

```json
{"company": "Acme", "logo": "logo.svg", "accent": "#0B5FFF", "accent2": null,
 "font": {"family": "system-ui", "file": null},
 "locale": "en-US", "currency": "USD", "theme": "auto"}
```

`spec.json`

```json
{"title": "Sales", "subtitle": "Revenue by region, Jan to Nov 2026", "as_of": "2026-11-30",
 "source": "BigQuery sales.orders", "sample_data": true,
 "period": {"field": "month", "current": ["2026-11"], "previous": ["2026-10"]},
 "filters": [{"field": "region", "label": "Region"}],
 "metrics": {
   "revenue": {"label": "Revenue", "type": "sum", "field": "revenue", "format": "currency",
               "currency": "INR", "good": "up", "definition": "Invoiced sales, excluding tax"},
   "margin": {"label": "Margin", "type": "ratio", "num": "profit", "den": "revenue",
              "format": "percent", "good": "up", "definition": "Profit / revenue"},
   "customers": {"label": "Customers", "type": "fixed", "value": 412, "previous": 398,
                 "format": "number", "good": "up", "definition": "Unique buyers"}},
 "sections": [{"heading": "Overview", "note": null, "blocks": [
   {"type": "kpis", "metrics": ["revenue", "margin", "customers"]},
   {"type": "line", "title": "Revenue by month", "metric": "revenue", "by": "month", "width": "full"},
   {"type": "table", "title": "Detail", "by": ["region"], "metrics": ["revenue", "margin"]}]}],
 "controls": {"revenue": 1250000}}
```

Block types: `kpis`, `line`, `bar`, `compare`, `stacked` (needs `split`), `table`, `custom` (needs `option`, a JSON ECharts option). `width` is `full` or `half`. `good` is `up`, `down` or `neutral`. `controls` holds source totals over the current period, or over all rows when there is no `period`. `data.json` is a list of flat rows.

## Files

| Path under `skill/brand-dashboards/` | Responsibility |
|---|---|
| `scripts/colors.py` | Shades and contrast from the accent colour |
| `scripts/check.py` | Validates brand, spec and data; totals; advice |
| `scripts/build.py` | Command line: spec + data + brand → HTML |
| `scripts/make_brand.py` | Command line: brand details → company ZIP |
| `template/page.html`, `style.css` | Page shell and the fixed look |
| `template/metrics.js` | Pure functions: filter, aggregate, change, format |
| `template/app.js` | Draws cards, charts, tables, filters, theme switch |
| `template/vendor/` | ECharts, its licence and notice |
| `brand/` | Neutral default brand and logo |
| `SKILL.md`, `references/*.md` | Instructions for the model |

Tests live in `tests/`, samples in `examples/`, both at the repo root.

---

### Task 1: Brand colours

**Files:** Create `scripts/colors.py`; test `tests/test_colors.py`.

**Produces:** `contrast(a: str, b: str) -> float`; `palette(accent: str, accent2: str | None) -> dict` returning `{"light": {...}, "dark": {...}}`, each with keys `page card line grid text muted accent on_accent series good bad warn` (`series` is a list of 6).

- [ ] Run `git init` in the project folder and add `.gitignore`.
- [ ] Write failing tests:
  - `contrast("#000000", "#FFFFFF")` is 21 within 0.01.
  - For `#FFE600`, `#0B5FFF`, `#101010` and `#FFFFFF`, in both modes: `text`, `muted`, `good`, `bad` on `card` and `on_accent` on `accent` are at least 4.5; `accent` on `card` is at least 3.
  - `palette("blue", None)` raises `ValueError` naming the bad value.
- [ ] Implement with the WCAG luminance formula. Move the accent's lightness in small steps until it passes; keep its hue.
- [ ] Run `pytest tests/test_colors.py`: all pass. Commit.

### Task 2: Checks and safe build

**Files:** Create `scripts/check.py`, `scripts/build.py`, `template/page.html`, `brand/brand.json`, `brand/logo.svg`; test `tests/test_check.py`, `tests/test_build.py`.

**Consumes:** `palette`.

**Produces:** `check_brand(brand: dict, folder: Path) -> list[str]`, `check_spec(spec: dict, rows: list) -> tuple[list[str], list[str]]` (errors, advice), `total(metric: dict, rows: list) -> float | None`, `build(spec, rows, brand, brand_dir) -> str`. Command: `python build.py --spec s.json --data d.json --out o.html [--brand DIR]`; exit code 1 and no output file on any error.

- [ ] Write failing tests for errors:
  - Unknown metric, field, block type or `width` is named in the message.
  - `controls` revenue 100 against rows adding to 99 fails and shows both numbers; a difference within 0.01% passes.
  - Rows holding two values in a `currency` column fail for a `sum` currency metric, unless `period`, a filter default or the metric's `where` leaves one currency.
  - An SVG logo with `<script`, `onload=`, `javascript:`, `<foreignObject` or an external `href` is rejected.
  - A `custom` option containing a `function` string, an external URL or a raw-HTML `formatter` is rejected.
- [ ] Write failing tests for advice: 12 KPIs, columns named like `email`, `phone` or `passport`, more than 5,000 rows, and metrics with no `controls` each give advice and still build.
- [ ] Write a failing test that a region called `</script><img src=x onerror=alert(1)>` leaves no raw `</script><img` in the HTML.
- [ ] Implement. Put data in `<script type="application/json">` with `<`, `>`, `&`, U+2028 and U+2029 escaped as `\uXXXX`. Embed the logo and font as data URIs.
- [ ] Run both test files: all pass. Commit.

### Task 3: Metric calculations and formats

**Files:** Create `template/metrics.js`; test `tests/metrics.test.js`, `tests/test_parity.py`.

**Produces:** `applyFilters(rows, selected)`, `value(metric, rows)`, `change(current, previous, metric)` returning `{text, direction, tone} | null`, `format(value, metric, brand, compact)`. Works in a browser and in Node.

- [ ] Write failing tests:
  - Margin for profit 10/revenue 100 and profit 90/revenue 300 is 25%, not 20%.
  - Zero denominator, null and missing values format as "–".
  - `change` is null when the previous value is null or 0. Ratios change in "pp". A cost (`good: "down"`) that falls has direction `down` and tone `good`.
  - Formats: USD in `en-US`, INR in `en-IN` (`₹12,50,000`), JPY with no decimals, KWD with 3 decimals, EUR in `de-DE`, AED in `en-AE`. Compact INR in `en-IN` uses L and Cr.
  - A `fixed` metric ignores filters and is marked "not filtered" while any filter is active.
- [ ] Implement, then add a parity test: Python `total` and JavaScript `value` agree on 200 seeded random rows.
- [ ] Run `node --test tests/` and `pytest tests/test_parity.py`: all pass. Commit.

### Task 4: The fixed template

**Files:** Create `template/style.css`, `template/app.js`, `template/vendor/*`; modify `template/page.html`; test `tests/test_page.py` (Playwright, development only).

**Consumes:** everything above. **Produces:** the finished page.

- [ ] Add ECharts 5.5.1 with its LICENSE and NOTICE. Ask the owner before downloading; record the source URL and SHA-256.
- [ ] Write failing browser tests on a page with every block type:
  - 1, 4 and 13 KPIs all show, with no sideways scrolling at 390 px and 1280 px.
  - Changing a filter updates KPIs, charts and tables. No matching rows shows "No data for this selection".
  - The theme switch changes chart colours. Printing hides controls. Filters and table sorting work by keyboard.
  - No console errors and no network requests.
- [ ] Implement the layout in the design. Each chart has a title, a tooltip and a text description for screen readers. Custom charts take the brand's colours and fonts.
- [ ] Run tests, then look at screenshots in light, dark and phone sizes and fix what looks wrong. Commit.

### Task 5: Company setup

**Files:** Create `scripts/make_brand.py`; test `tests/test_make_brand.py`.

**Consumes:** `check_brand`, `build`. **Produces:** command `python make_brand.py --brand-json b.json [--logo F] [--font F] --out DIR`, which writes `<slug>-dashboards.zip` and `sample.html`.

- [ ] Write failing tests:
  - "Acme & Sons Ltd" gives `acme-sons-ltd-dashboards.zip` with one top folder of the same name and a matching `name:` in `SKILL.md`.
  - The description mentions the company and is at most 1,024 characters.
  - A dashboard built from the unzipped skill contains the company's accent and logo.
  - Company names in non-Latin script need a `--slug`, with a clear message. "Claude Co" is refused as a skill name with the same message.
  - Running setup again from an existing company skill keeps its brand values unless changed.
- [ ] Implement, run tests, commit.

### Task 6: Skill instructions

**Files:** Create `SKILL.md`, `references/setup.md`, `build.md`, `sources.md`.

- [ ] Use the skill-creator skill. `SKILL.md` is under 200 lines and covers when to use it, the two flows and the rule never to hand-write HTML, colours or chart code.
- [ ] `setup.md`: questions in one message, with defaults. Show `sample.html` and get approval before giving the ZIP.
- [ ] `build.md`: read the data first; ask one message of questions with suggestions; the user's choice wins; give best-practice advice once. Includes the `spec.json` reference and a guide to which chart answers which question.
- [ ] `sources.md`: use existing connections, read only; summarise in SQL; run the control total as a separate query; checks for BigQuery cost, Snowflake warehouse use, time zones and CSV number formats; never ask for passwords.
- [ ] Check every command and field in the documents against the scripts. Commit.

### Task 7: Examples and honest test

**Files:** Create `examples/` (generator, 3 datasets, 2 brands, finished dashboards), `docs/test-results.md`; test `tests/test_uniform.py`.

- [ ] Generate seeded data for sales (USD), subscriptions (EUR) and operations (INR). Build all 6 combinations of dataset and brand.
- [ ] Test that dashboards in one brand share the same header, footer, styles and card structure, and that the two brands differ only in brand values.
- [ ] Run the same prompt and CSV with and without the skill, 3 times each. Record model, date and results, including anything that went badly.
- [ ] Fix problems found, run every test again, commit.

### Task 8: Ready to publish

**Files:** Create `README.md`, `LICENSE`, `CONTRIBUTING.md`, `docs/launch-posts.md`.

- [ ] README: what it does, before and after picture, install steps for each product, rebranding, snapshot and data-privacy limits, what was and wasn't tested, credit to Robin von Malottki's article as inspiration.
- [ ] Scan all files and git history for secrets, client names and personal paths.
- [ ] Draft X and LinkedIn posts and run the `humanizer` skill on them. Claims must match `docs/test-results.md`.
- [ ] Give the owner the ZIP to try in claude.ai and ChatGPT. Ask before creating the GitHub repo and before each post.
