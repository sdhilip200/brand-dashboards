# Brand Dashboards

An open-source skill for Claude and other AI assistants that support `SKILL.md`. It builds every dashboard in your
company's own template, whoever asks and whatever the data source.

Ask an assistant for a dashboard three times and you get three designs. These came from the same prompt and the same CSV:

![Three dashboards made without the skill, each with a different layout and no company branding](docs/images/without-skill.png)

With the skill, three separate runs gave this:

![Three dashboards made with the skill, all with the same logo, colours, header and cards](docs/images/with-skill.png)

The numbers were right both ways. The skill changes the design and adds a check on the totals. See the
[test results](docs/test-results.md), including what we have not tested.

## How it works

The assistant decides what to show and writes two small files, one with settings and one with summarised data. A script
checks them and fills in a fixed template. The assistant never writes the layout, colours or chart code, so they can't
drift.

1. Set up your brand once. Give a logo, a colour code, a font and a currency, look at a sample, and get your company's own
   skill as a ZIP.
2. Your team installs the ZIP and asks for dashboards. The skill looks at the data, asks which KPIs and charts you want, with
   suggestions, and then builds the page.
3. In Claude, the dashboard opens as an artifact when the app allows it. It starts private, and you can share the link with
   colleagues. You also get an HTML file that opens offline.

You can use any number of KPIs, charts, tables and sections, in any order. The skill suggests good practice, and you decide.

## Install

You need Python 3.9 or later wherever the assistant runs code. There is nothing else to install.

**Claude Code**

```bash
git clone https://github.com/sdhilip200/brand-dashboards.git
cp -r brand-dashboards/skill/brand-dashboards ~/.claude/skills/
```

**Claude app:** zip the `skill/brand-dashboards` folder and upload it as a custom skill. Code execution must be turned
on, and on Team and Enterprise plans an admin may need to allow it. See
[Claude's help page](https://support.claude.com/en/articles/12512180-use-skills-in-claude).

**Codex:** copy the same folder to `~/.agents/skills/`, then type `$brand-dashboards` in Codex. We have not tested this yet.

```bash
cp -r brand-dashboards/skill/brand-dashboards ~/.agents/skills/
```

**ChatGPT:** upload the same ZIP under Skills. This depends on your plan and your admin's settings, and we have not tested it yet.

Then ask: *"Set up our dashboard brand."*

## Rebrand it for another company

Ask for the setup again with the new logo and colours, or run it yourself:

```bash
python skill/brand-dashboards/scripts/make_brand.py --brand-json brand.json --logo logo.svg --out out
```

```json
{"company": "Acme", "accent": "#0B5FFF", "locale": "en-US", "currency": "USD"}
```

Open `out/sample.html` to check the look, then install `out/acme-dashboards.zip`. The other shades are worked out for you
and adjusted until text is readable in light and dark mode.

## What you get

- Data from BigQuery, Snowflake, other databases, CSV or Excel, through the connection your assistant already has. The
  skill never asks for a password.
- Any currency, written the local way: $1,250,000, ₹12,50,000 or 1.250.000 €. Different currencies are never added together.
- KPI cards, line, ranked bar, comparison and stacked charts, tables, and custom charts for anything else.
- Filters that recalculate ratios such as margin properly. They are never averaged.
- A build that stops when the dashboard's totals don't match a separate total from the source.
- Light, dark, phone and print layouts.

Open the files in [`examples/dashboards`](examples/dashboards) to try it with made-up data.

## Before you share a dashboard

- It is a snapshot. Build it again to refresh it.
- Anyone who has the file can read all the data in it. Filters don't hide anything, so leave out personal details.
- It does not replace a BI tool's logins or row-level access.
- Buttons and labels in the template are in English. Titles, numbers and dates can follow any language.

## Credits

Inspired by Robin von Malottki's article
[Teaching Claude My Dashboard Style With One Reusable Skill](https://towardsdatascience.com/teaching-claude-my-dashboard-style-with-one-reusable-skill/).
Charts by [Apache ECharts](https://echarts.apache.org) (Apache License 2.0).

[MIT licence](LICENSE). [How to contribute](CONTRIBUTING.md).
