# Contributing

1. Install the development tools: `pip install pytest playwright && playwright install chromium`, plus Node 20 or later.
2. Write a test that fails, then change the code.
3. Run everything:

   ```bash
   python examples/generate.py
   python -m pytest
   node --test tests/metrics.test.js
   ```

Please keep these rules:

- The scripts in `skill/` use only the Python standard library, and dashboards make no network requests.
- `total()` in `scripts/check.py` and `value()` in `template/metrics.js` must always agree.
- Best practice is a suggestion. Only wrong or unsafe output may stop a build.
- Sample data is made up and says so. Never commit real company data.
