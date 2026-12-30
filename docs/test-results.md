# Test results

29 December 2026. Six fresh Claude Sonnet agents got the same prompt and the same made-up CSV. Three had a company version
of this skill and three did not.

> Build me a sales dashboard for Harbour Foods as a single HTML file from sales.csv in this folder. It is for the sales
> director, comparing January to November 2026 with the same months last year. The data is made-up sample data. Just build
> it, do not ask me questions. Save it as dashboard.html.

| | Without the skill (3 runs) | With the skill (3 runs) |
|---|---|---|
| Layout and style | 3 different layouts | The same template each time |
| Company logo and colour | None (they weren't given any) | On all 3 |
| Revenue and growth | $10.47M, +9.2% | $10.47M, +9.2% |
| Totals checked by the build | No built-in check | Yes, on all 3 |
| Built on the first try | Yes | Yes |
| File size | 27 to 37 KB | about 1.1 MB, because the chart library is inside |

## Where the runs without the skill did better

- All three put a written summary at the top. Only some of the skill's runs did.
- Their tables showed change from last year for each region. The skill's tables could not at the time.
- One warned on the page itself that the 2026 plan was identical to 2025. The skill's runs only said so in chat.

## What we changed afterwards

- Tables can show the change from the previous period.
- The build can check last year's totals as well as this year's.
- The instructions now ask for a short summary, for data problems to be noted on the page, and for a look at the finished
  page. They also explain which dates each chart shows, which all three skill runs found unclear.

A separate review of the code found 17 important problems, now fixed, each with a test. The worst three: currencies could be
added together when the currency column had an unusual name, amounts could show the wrong currency symbol, and a company ZIP
could include data files left in the skill's folder. The comparison was not repeated after these changes, but the three
dashboards were rebuilt with the fixed version and their totals still match.

## First try in the Claude desktop app

A person installed the skill and asked for a sales dashboard without naming it. Claude chose the skill by itself and the main
figures were right. It also built straight away, without asking about the brand, KPIs or visuals, and used a logo it found
next to the CSV. The instructions now say to ask first and never to use a found logo without a yes.

We then gave the same message to two fresh Claude Sonnet agents, with a logo file beside the CSV. Both stopped and asked
about KPI cards, visuals and filters before building. The one without a brand also asked about the logo and colour. The one
with a company brand did not. A sample dashboard was also created as a Claude artifact, and it displayed correctly.

## Not tested

- ChatGPT and Codex.
- Live BigQuery and Snowflake connections. The tests used a CSV.
- Creating the artifact from start to finish in a fresh chat, and sharing it with a colleague.
- Other models.
