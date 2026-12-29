# Writing `spec.json` and `data.json`

## `data.json`

A list of flat rows. Numbers are plain numbers (`1250.5`, not `"$1,250.50"`). Missing values are `null`.

```json
[{"month": "2026-10", "region": "North", "revenue": 50000, "profit": 14000},
 {"month": "2026-11", "region": "North", "revenue": 60000, "profit": 18000}]
```

Columns the spec does not use are left out of the finished file.

## `spec.json`

```json
{
  "title": "Sales performance",
  "subtitle": "What this shows, the period, and any limit such as a missing month.",
  "as_of": "2026-11-30",
  "source": "BigQuery sales.orders",
  "period": {"field": "month", "current": ["2026-11"], "previous": ["2026-10"]},
  "filters": [{"field": "region", "label": "Region"}],
  "metrics": {
    "revenue": {"label": "Revenue", "type": "sum", "field": "revenue", "format": "currency",
                "good": "up", "definition": "Invoiced sales, excluding tax"},
    "margin": {"label": "Margin", "type": "ratio", "num": "profit", "den": "revenue", "format": "percent",
               "good": "up", "definition": "Profit / revenue"},
    "buyers": {"label": "Customers", "type": "fixed", "value": 412, "previous": 398, "format": "number",
               "good": "up", "definition": "Unique buyers in the month"}
  },
  "sections": [
    {"heading": "Are we growing?", "blocks": [
      {"type": "kpis", "metrics": ["revenue", "margin", "buyers"]},
      {"type": "line", "title": "Revenue by month", "metric": "revenue", "by": "month", "width": "full"},
      {"type": "table", "title": "Region detail", "by": ["region"], "metrics": ["revenue", "margin"]}]}
  ],
  "controls": {"revenue": 60000, "margin": 0.3}
}
```

**Top level**

- `title`, `as_of` and `source` are required. Dates are `YYYY-MM-DD`.
- `sample_data: true` adds a "made up" label. Always use it for invented data.
- `period`: `current` drives KPIs and most charts; `previous` drives the change. List every value, for example 11 months
  each. Put both lists in the same order, so January lines up with January. Optional `current_label` and
  `previous_label`, such as "Jan – Nov 2026". Leave `period` out if the data has no dates.
- `controls`: totals from the separate query, over the current period, before any filter.

**Metrics.** Any number.

| Setting | Meaning |
|---|---|
| `type` | `sum` adds `field`. `ratio` adds `num` and `den`, then divides. `fixed` shows `value` and ignores filters |
| `format` | `currency`, `number` or `percent`. Percent values are fractions: 0.3 is 30% |
| `currency` | Any currency code. Default is the brand's |
| `good` | `up`, `down` (costs, churn, late deliveries) or `neutral`. Ask if unsure |
| `where` | Count only matching rows, such as `{"currency": "INR"}` |
| `decimals` | Only when the usual number of decimals is wrong |
| `definition` | Shown at the bottom of the page. Always write one |

**Filters.** Each has a `field` and `label`. Optional `default`. `"all": false` removes the "All" choice and needs a
default; use this for a currency filter when the data has several.

**Blocks.** Any number, in any order. `width` is `half` (default) or `full`. Optional `note` adds a line under the title.

| `type` | Answers | Needs |
|---|---|---|
| `kpis` | How are we doing? | `metrics` |
| `line` | How is it changing? | `title`, `metric` or `metrics`, `by`; optional `split` for one line per group |
| `bar` | Which is biggest? | `title`, `metric`, `by`; optional `top` (default 15, the rest become "Other") |
| `compare` | Are we ahead of last period? | `title`, `metric`, `by` |
| `compare` | Are we ahead of plan? | `title`, `metrics` (actual first, then plan), `by` |
| `stacked` | What is it made of? | `title`, `metric` (a sum), `by`, `split`; beyond six groups the smallest become "Other" |
| `table` | What is behind it? | `title`, `by` (a list), `metrics` |
| `custom` | Anything else: funnel, map, scatter, gauge | `title`, `option` |

`custom` takes an Apache ECharts option as plain JSON, without functions, HTML, links or colours. Brand colours and fonts are
added for you. It does not react to filters, so prefer the other types.

## Suggestions worth making

- Start with the answer: KPIs first, then the trend, then the breakdown, then the table.
- About four KPIs per group. More than six is easier to read in two sections.
- Name sections as questions the reader has.
- Metrics in different units need separate charts.
- Compare with the same months last year when the business is seasonal.
- A trend needs at least three points.

These are suggestions. The user decides.
