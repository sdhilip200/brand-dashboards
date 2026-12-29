# Brand Dashboards: design

Working name: `brand-dashboards` ("dashboard-kit" is already used on GitHub). Status: approved by the owner on 29 Dec 2026 with two changes:
any currency, and no limits on what a dashboard contains (the skill only suggests best practice).

## Why

Teams connect BigQuery, Snowflake, another database or a CSV to Claude or ChatGPT and ask for a dashboard. Every one
comes out looking different. They want every dashboard to use the same company template, whoever builds it and whatever
the data source. A different company needs a different template, and changing it must be easy.

## Goals

1. Same header, KPI cards, filters, charts, table and footer on every dashboard from one company.
2. Rebrand without code: logo, colour codes, font, number format.
3. Ask a few useful questions, with suggestions taken from the data, before building.
4. Safe to open source: neutral default brand, made-up data only.
5. Clients design the content they want: any number of KPIs, metrics, charts and sections, in any order. The skill
   suggests best practice and explains why, but the client's choice always wins.

## Not in version 1

- Live-updating dashboards, logins or per-user access.
- Reading Power BI or Tableau files.
- A visual editor in the browser.
- Moving, storing or asking for database passwords.

It has failed if two dashboards from one company look like different products, or if a number on the page is wrong.

## Approaches considered

1. Style rules only: flexible, but layouts still vary.
2. **Fixed template plus a brand file: chosen by the owner.** Most uniform and easy to rebrand. Unusual charts must be
   added to the template first.
3. Hosted web app: live data and logins, but hosting and security for every client. Possible later.

## How it works

### Setup, once per company

"Set up our dashboard brand." The skill asks for company name, logo (PNG or SVG), main colour, optional second colour,
font, currency, number and date format, and light, dark or both. It works out the remaining shades, checks that text is
readable on them, and shows a sample dashboard. After approval it creates `<company>-dashboards.zip`: the same skill with
that company's brand inside. The company installs that ZIP, and staff are never asked about colours.

A ZIP is needed because a skill uploaded to a chat app can't be relied on to save changes to itself. To change the brand
later, run setup again and install the new ZIP.

### Build, every dashboard

1. Look at the data through whatever connection the person already has, or the CSV.
2. Ask one short set of questions, each with a suggested answer from the data: who is it for and what do they decide;
   which KPIs (suggests about 4, any number allowed); which period and comparison; which filters; which charts.
3. Query summarised data, not raw rows.
4. Write a small settings file and data file. A script checks them and makes one HTML file.
5. Compare the totals on the page with a separate total from the source. If they differ, no dashboard is produced.
6. Return the HTML and list the definition used for each KPI.

The model never writes page layout, colours or chart code.

## What is fixed and what is free

| Fixed by the brand (uniform) | Free for each dashboard |
|---|---|
| Logo, colours, fonts, spacing | Number and choice of KPIs and metrics |
| How a KPI card, chart, table and filter looks | Which charts, how many, their order and width |
| Header, footer, data date, source | Sections, headings, notes, filters, tables |
| Number format (currency can be set per KPI) | Custom charts, drawn in the brand's colours and fonts |

Best-practice advice (for example "12 KPIs is hard to scan; group them into sections?") is given once and never blocks.
Only wrong or unsafe output blocks: totals that don't match, broken settings, unescaped data.

## The template (suggested starting layout)

    [logo]  Title                               Data as of 30 Nov 2026
            One sentence: what, which period    Source: BigQuery sales.orders
    [Region v] [Product v] [Period v]                             [light/dark]
    +-- KPI --+ +-- KPI --+ +-- KPI --+ +-- KPI --+
    | value   | | value   | | value   | | value   |
    | ^ +2.8% | | v -1.1% | | ...     | | ...     |
    +---------+ +---------+ +---------+ +---------+
    +---- main chart, full width ----------------+
    +---- chart ---------+ +---- chart ----------+
    +---- detail table, sortable ----------------+
    Footer: KPI definitions, source, company name

- Charts in v1: line, ranked bars, this period vs last period or plan, stacked columns. Plus the table, and a custom
  chart option for anything else.
- One accent colour. Green and red only for good and bad, always with an arrow and sign. Each KPI says whether up is good.
- Phone layout, print layout, light and dark.

## Builder's calls (not discussed with the owner)

- **Script:** Python with no extra packages, because some environments can't install any.
- **Charts:** Apache ECharts, bundled in the file, so dashboards open with no internet. Files will be roughly 1 MB.
- **Formats:** every ISO currency code (USD, INR, NZD, JPY, AED ...) and every standard locale, using the browser's
  built-in formatting, so symbol, position and decimals are right for each. Large numbers shorten the local way (K/M,
  lakh/crore). A dashboard can show more than one currency, but never adds different currencies together.
- **Fonts:** a system font by default. A company can supply a font file it is licensed to use.
- **Filters and ratios:** each KPI is marked as a sum or a ratio. Ratios such as margin are recalculated from their parts
  after filtering, never averaged. Counts of unique customers can't be added up, so they show as "not filtered".
- **Safety:** text from the data is escaped, SVG logos containing scripts are rejected, and columns that look personal
  (email, phone, ID) are flagged before they go into a file.
- **Licence:** MIT, with ECharts' own Apache 2.0 notice.

## Files

    brand-dashboards/
      README.md  LICENSE
      skill/brand-dashboards/
        SKILL.md                     when to use it, and the two flows
        references/setup.md          setup questions
        references/build.md          choosing KPIs and charts, writing the settings file
        references/sources.md        BigQuery, Snowflake, other databases, CSV
        brand/brand.json, logo.svg   neutral default
        template/                    page, styles, chart code, ECharts
        scripts/make_brand.py        brand details -> company ZIP
        scripts/build.py             settings + data -> checked HTML
      examples/                      made-up data, two sample brands, finished dashboards
      tests/

## Checking it works

- Automated tests: totals, ratios after filtering, number formats, escaping, unreadable colours, mismatched totals.
- Uniformity: 3 different datasets (sales, subscriptions, operations) in 2 brands. Structure must match within a brand.
- With and without the skill, using the same prompt and data, for an honest before and after.
- Opened in a browser on desktop and phone, in light and dark.
- Tested in Claude Code first. ChatGPT and claude.ai need an upload from the owner's account. Until that is done, the
  README and posts must not claim they are tested.

## Known limits

- Each dashboard is a snapshot. To refresh it, run it again.
- Anyone with the file can see all the data in it. Filters are not access control.
- ChatGPT skills are for eligible Business, Enterprise, Healthcare and Edu workspaces, subject to admin settings.
- claude.ai custom skills need a paid plan with code execution on.

## Publishing

The GitHub repo and the X and LinkedIn posts are drafted, then published only after the owner approves each one.
