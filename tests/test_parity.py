"""The Python check and the page must work out the same totals."""
import json
import random
import subprocess

import pytest
from check import total
from conftest import SKILL

METRICS = [
    {"type": "sum", "field": "a"}, {"type": "ratio", "num": "a", "den": "b"},
    {"type": "sum", "field": "a", "where": {"g": "x"}}, {"type": "ratio", "num": "a", "den": "b", "where": {"g": "none"}}]


def test_python_and_javascript_agree():
    rng = random.Random(7)
    rows = [{"a": rng.choice([None, round(rng.uniform(-50, 900), 2)]), "b": rng.randint(0, 40), "g": rng.choice("xyz")}
            for _ in range(200)]
    script = (f"const M=require({json.dumps(str(SKILL / 'template' / 'metrics.js'))});"
              "const [m,r]=JSON.parse(require('fs').readFileSync(0));console.log(JSON.stringify(m.map(x=>M.value(x,r))))")
    done = subprocess.run(["node", "-e", script], input=json.dumps([METRICS, rows]), capture_output=True, text=True, check=True)
    for metric, js in zip(METRICS, json.loads(done.stdout)):
        py = total(metric, rows)
        assert js == (None if py is None else pytest.approx(py))
