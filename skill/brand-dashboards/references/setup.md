# Set up a company's brand

Done once per company. The result is a ZIP the company installs, so nobody has to choose colours again.

## 1. Ask, and wait for the answers

Only the first two are needed. Offer the default for the rest. Never fill in a name, logo or colour from a file you found.

| Ask for | Default |
|---|---|
| Company name | none, required |
| Main colour, as a code like `#0B5FFF` | none, required. If they have a logo, suggest its main colour |
| Logo file, SVG or PNG, up to 500 KB | the company name in text |
| Second colour | none |
| Font name, and a font file if they have a licence to share it | the computer's own font |
| Number and date style, such as `en-US`, `en-IN`, `de-DE` | from their location, or `en-US` |
| Main currency, any code such as USD, INR, AED | USD. Each KPI can use another |
| Light, dark or both | both, following the reader's computer (`auto`) |

If they give a website or brand guide, read the values from it and confirm them. Do not guess a colour code.

## 2. Write `brand.json`

```json
{"company": "Acme", "accent": "#0B5FFF", "accent2": null, "font": {"family": "Inter", "file": null},
 "locale": "en-US", "currency": "USD", "theme": "auto"}
```

When changing an existing brand, include only what changes.

## 3. Build the sample and the ZIP

```bash
python <this skill's folder>/scripts/make_brand.py --brand-json brand.json --logo logo.svg --out out
```

Run it from the user's working folder, not from the skill's folder.

Leave out `--logo` or `--font` if there is none. If the name cannot be used as a skill name, add `--slug short-name`.

The name is remembered for later changes.

The script works out the other shades. A second colour that looks too much like the first is left out of charts. A very pale or dark brand colour is adjusted on charts and buttons so it can be
read; the line under the header keeps the exact colour. Tell the user if that happens.

## 4. Show `out/sample.html` and wait for a yes

Show the page itself, as an artifact if you can. It uses made-up numbers. Change the settings and run step 3 again until they are happy. Only then give them the ZIP.

## 5. Explain how to install it

- **Claude app:** upload the ZIP as a custom skill in the settings for skills. An owner can share it with the whole team.
- **Claude Code:** unzip it into `~/.claude/skills/`, or `.claude/skills/` in a project.
- **ChatGPT:** upload it under Skills, if their plan and admin allow it.
- Turn off any other dashboard skill, including the general `brand-dashboards`, so only one answers.

Menu names change, so describe the place rather than promising exact button names.
