---
name: brand-dashboards
description: Builds dashboards in one fixed company template, so every dashboard has the same logo, colours, header, KPI cards, filters, charts and tables, whoever makes it and whatever the data source. Works with BigQuery, Snowflake, any other database, and CSV or Excel files, in any currency. Use this skill whenever someone asks for a dashboard, KPI report, scorecard, metrics page or chart page, wants to replace a Power BI, Tableau or Looker report, or wants to set up or change their dashboard branding, logo or colours, even if they do not mention a template.
---

# Brand dashboards

You decide **what** a dashboard shows. The template decides **how it looks**. You write two small files; a script checks
them and builds one HTML file that works offline.

Never write or edit the HTML, CSS, colours or chart code yourself, and never patch the finished file. Hand-made pages are
exactly how dashboards stop matching. If the template cannot do something, use a `custom` chart or tell the user.

## Which job is it?

Look at `brand/brand.json`.

- **The company is "Your brand", or the user wants to change logo, colours, font or currency:** follow
  `references/setup.md`. If they want a dashboard straight away, offer the neutral look now and setup later.
- **Otherwise, build a dashboard:** follow the steps below. Do not ask about colours, fonts or logos. They are settled.

## Build a dashboard

1. **Look at the data first.** Read `references/sources.md`. Find the columns, the dates covered and the likely measures.
2. **Ask one short message of questions,** each with your suggested answer from the data, so the user can just say "yes":
   - Who is it for, and what do they decide with it?
   - Which KPIs? Suggest about four, with how each is worked out. Any number is fine.
   - Which period, and compared with what?
   - Which filters and charts?

   Skip anything they already told you. If they said "just build it", use your suggestions and say what you chose.
3. **Query summarised data,** not raw rows. Then get each KPI's total separately, for the current and the previous period.
   For a CSV or Excel file, add up the original file with a separate few lines of code.
4. **Write `spec.json` and `data.json`** as described in `references/build.md`. Keep them, and the dashboard, in the user's
   working folder. Never save anything inside this skill's folder.
5. **Build:**

   ```bash
   python <this skill's folder>/scripts/build.py --spec spec.json --data data.json --out dashboard.html
   ```

   Run it from the working folder. It needs Python 3.9 or later and nothing else.
6. **If it says "Not built",** fix the cause. If totals do not match, the query is usually wrong: look for duplicated rows
   from a join, a different date range or a missing filter. Never change a control total to make it pass.
7. **Look at the page** if you can open a browser or take a screenshot. Check the title, the periods, the currency symbol
   and any blank chart. If you cannot look, say so.
8. **Give the user the HTML file** and, briefly: how each KPI is defined, which totals were checked against the source,
   which were not, and anything you assumed. If the data itself looks wrong, such as a plan identical to last year's, say so
   here and in a `note` on the page, because the page gets shared without your message.

## Best practice is advice

The script prints suggestions. Pass on the useful ones once, with the reason, then do what the user wants. Twelve KPIs or
twenty charts is their choice. Only these stop a build: totals that do not match, broken settings, unsafe content, and
adding different currencies together.

## Tell the user when it matters

- The dashboard is a snapshot. To refresh it, build it again with the same `spec.json`. Offer to keep that file.
- Anyone who has the file can read all the data inside it. Filters do not protect anything. Leave out personal details.
