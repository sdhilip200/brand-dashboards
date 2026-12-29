---
name: brand-dashboards
description: Builds dashboards in one fixed company template, so every dashboard has the same logo, colours, header, KPI cards, filters, charts and tables, whoever makes it and whatever the data source. Works with BigQuery, Snowflake, any other database, and CSV or Excel files, in any currency. Use this skill whenever someone asks for a dashboard, KPI report, scorecard, metrics page or chart page, wants to replace a Power BI, Tableau or Looker report, or wants to set up or change their dashboard branding, logo or colours, even if they do not mention a template.
---

# Brand dashboards

You decide **what** a dashboard shows. The template decides **how it looks**. You write two small files; a script checks
them and builds one HTML page, which you show as an artifact where you can. It also works offline.

Never write or edit the HTML, CSS, colours or chart code yourself, and never patch the finished file. Hand-made pages are
exactly how dashboards stop matching. If the template cannot do something, use a `custom` chart or tell the user.

## Ask before you build

**Do not build anything until the user has answered.** A clear request, such as "build me a sales dashboard from this file",
is not an answer. Reading the data first is fine, and makes your suggestions better. If you have a tool that shows questions
with choices, use it. Otherwise send one short message. Put your suggestion first, and always let them write their own answer.

Skip a question only if the user already answered it. Skip all of them only if the user says something like "just build it"
or "don't ask". Then use your suggestions, keep the neutral look if there is no brand, and say what you chose.

Never use a logo, company name or colour that you found in a file or folder. You may offer it as a choice: "I found
harbour-logo.svg. Use it?" Only the user can say yes.

### 1. The brand, only if it is not set up

Look at `brand/brand.json`. If the company is anything other than "Your brand", the brand is settled: do not ask about it.
If it is "Your brand", or the user wants to change the look, ask:

- **Company name?**
- **Logo?** Ask them to attach an SVG or PNG, or choose no logo.
- **Main colour, as a code like `#0B5FFF`?** And a second colour, if they have one. If they attach a logo, suggest its colour.
- **Currency, and light, dark or both?**

Then follow `references/setup.md`. If they choose to skip branding, use the neutral look for now.

### 2. The dashboard, every time

Look at the data (read `references/sources.md`), then ask:

- **How many KPI cards, and which metrics?** Suggest about four from their data, by name, with how each is worked out.
- **Which visuals?** Suggest three to five, each with the question it answers, such as "Revenue by month: are we growing?".
  Offer the other kinds too: line, ranked bar, comparison, stacked, table, or something custom.
- **Which period, compared with what, and which filters?**
- **Who is it for, and what do they decide with it?**

Any number of KPIs and visuals is fine. If the user says "you choose", that is an answer.

## Build the dashboard

1. **Check you have answers** to the questions above.
2. **Settle the brand.** If you just made a company ZIP and it is not installed yet, unzip it in the working folder and use
   the `scripts/build.py` inside it.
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
8. **Show the dashboard,** as described below.
9. **Say briefly** how each KPI is defined, which totals were checked against the source, which were not, and anything you
   assumed. If the data itself looks wrong, such as a plan identical to last year's, say so here and in a `note` on the
   page, because the page gets shared without your message.

## Show the dashboard

A file path is not enough. The user should see the dashboard, and be able to share it with colleagues.

- **If you can publish an artifact from a file:** publish `dashboard.html` as `index.html`, exactly as built, with the
  dashboard's title. A new artifact is private. Give the link, and say that they can share it from the artifact's own Share
  menu. Never share it yourself. Follow any rules the publishing tool gives, except those about design: the template is the
  design.
- **If you can only show or attach files:** present `dashboard.html` so that it opens in the conversation.
- **If you can do neither:** give the file's location and say how to open it.

Never retype or shorten the page to make it fit, and never build a second version for the artifact. Give the HTML file as
well, for anyone who does not use Claude. If publishing fails, say so and give the file.

When the user asks for a change, edit `spec.json`, build again and publish to the **same** artifact, so that the link they
shared stays the same.

Before the first publish, tell them that everyone they share it with can read all the data in it.

## Best practice is advice

The script prints suggestions. Pass on the useful ones once, with the reason, then do what the user wants. Twelve KPIs or
twenty charts is their choice. Only these stop a build: totals that do not match, broken settings, unsafe content, and
adding different currencies together.

## Tell the user when it matters

- The dashboard is a snapshot. To refresh it, build it again with the same `spec.json`. Offer to keep that file.
- Anyone who has the file can read all the data inside it. Filters do not protect anything. Leave out personal details.
