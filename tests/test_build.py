import json
import subprocess
import sys

import pytest
from build import build
from conftest import SKILL

DEFAULT = SKILL / "brand"


def test_text_from_data_cannot_break_out(spec, rows, brand):
    rows[0]["region"] = "</script><img src=x onerror=alert(1)>"
    spec["title"] = "<b>{{DATA}}</b>"
    html = build(spec, rows, brand, DEFAULT)
    assert "</script><img" not in html
    assert "<b>{{DATA}}" not in html
    payload = html.split('id="data" type="application/json">')[1].split("</script>")[0]
    assert json.loads(payload)["rows"][0]["region"] == rows[0]["region"]


def test_columns_that_are_not_used_stay_out_of_the_file(spec, rows, brand):
    rows[0]["phone"] = "0400 000 000"
    assert "0400 000 000" not in build(spec, rows, brand, DEFAULT)


def test_page_has_brand_and_makes_no_outside_requests(spec, rows, brand):
    html = build(spec, rows, brand, DEFAULT)
    assert "#0b5fff" in html
    assert "default-src 'none'" in html
    assert 'src="http' not in html and "<link" not in html


def run(tmp_path, spec, rows):
    (tmp_path / "s.json").write_text(json.dumps(spec))
    (tmp_path / "d.json").write_text(json.dumps(rows))
    out = tmp_path / "o.html"
    done = subprocess.run([sys.executable, SKILL / "scripts" / "build.py", "--spec", tmp_path / "s.json",
                           "--data", tmp_path / "d.json", "--out", out], capture_output=True, text=True)
    return done, out


def test_command_writes_the_page(spec, rows, tmp_path):
    done, out = run(tmp_path, spec, rows)
    assert done.returncode == 0, done.stderr
    assert out.exists()


def test_command_writes_nothing_when_totals_differ(spec, rows, tmp_path):
    spec["controls"]["revenue"] = 5000
    done, out = run(tmp_path, spec, rows)
    assert done.returncode == 1
    assert "5,000" in done.stderr and "Traceback" not in done.stderr
    assert not out.exists()


@pytest.mark.parametrize("text", ["{not json", "[]", '"hi"'])
def test_broken_spec_file_gives_a_clear_message(spec, rows, tmp_path, text):
    run(tmp_path, spec, rows)
    (tmp_path / "s.json").write_text(text)
    done = subprocess.run([sys.executable, SKILL / "scripts" / "build.py", "--spec", tmp_path / "s.json",
                           "--data", tmp_path / "d.json", "--out", tmp_path / "n.html"], capture_output=True, text=True)
    assert done.returncode == 1 and "Traceback" not in done.stderr and "s.json" in done.stderr
