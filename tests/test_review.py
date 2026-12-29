"""Problems found by the independent review and the first test runs. Each one was reproduced before it was fixed."""
import json
import subprocess
import sys
import zipfile

import pytest
from build import build
from check import check_brand, check_spec
from colors import difference, palette
from conftest import SKILL
from test_make_brand import setup, unpack


def errors(spec, rows, currency="USD"):
    return " | ".join(check_spec(spec, rows, currency)[0])


def advice(spec, rows):
    return " | ".join(check_spec(spec, rows, "USD")[1])


@pytest.fixture
def loose(spec):
    del spec["controls"]
    return spec


def mixed(rows, name):
    for i, row in enumerate(rows):
        row[name] = "USD" if i % 2 == 0 else "INR"


# ---------- currencies ----------
@pytest.mark.parametrize("name", ["currency", "currency_code", "ccy", "Curr", "money_type"])
def test_mixed_currencies_are_found_whatever_the_column_is_called(loose, rows, name):
    mixed(rows, name)
    assert "INR" in errors(loose, rows)


def test_mixed_currencies_are_found_when_the_first_row_has_no_currency(loose, rows):
    mixed(rows, "currency")
    del rows[0]["currency"]
    assert "INR" in errors(loose, rows)


def test_margin_over_mixed_currencies_fails(loose, rows):
    mixed(rows, "currency")
    loose["metrics"]["revenue"].update(where={"currency": "USD"})
    assert "Margin" in errors(loose, rows)


def test_metric_currency_must_match_the_data(loose, rows):
    for row in rows:
        row["currency"] = "EUR"
    loose["metrics"]["revenue"]["currency"] = "GBP"
    assert "GBP" in errors(loose, rows) and "EUR" in errors(loose, rows)


def test_brand_currency_written_out_is_the_same_unit(loose, rows):
    loose["metrics"]["cost"] = {**loose["metrics"]["revenue"], "label": "Cost", "currency": "USD"}
    loose["sections"][0]["blocks"].append({"type": "line", "title": "x", "metrics": ["revenue", "cost"], "by": "month"})
    assert errors(loose, rows) == ""


# ---------- periods ----------
def test_uneven_months_fail(loose, rows):
    loose["period"].update(current=["2026-10", "2026-11"], previous=["2026-10"])
    assert "same number" in errors(loose, rows)


def test_previous_month_missing_from_the_data_fails(loose, rows):
    loose["period"]["previous"] = ["2025-10"]
    assert "2025-10" in errors(loose, rows)


def test_uneven_days_are_allowed_with_advice(loose, rows):
    for row in rows:
        row["month"] += "-01"
    loose["period"].update(current=["2026-11-01", "2026-11-02"], previous=["2026-10-01"])
    assert errors(loose, rows) == ""
    assert "days" in advice(loose, rows)


def test_period_type_must_match_the_data(loose, rows):
    for row in rows:
        row["month"] = 2026 if row["month"] == "2026-11" else 2025
    loose["period"].update(current=["2026"], previous=["2025"])
    assert "2026" in errors(loose, rows)
    loose["period"].update(current=[2026], previous=[2025])
    assert errors(loose, rows) == ""


def test_period_filter_default_must_be_a_current_period(loose, rows):
    loose["filters"].append({"field": "month", "label": "Month", "default": "2026-10"})
    assert "2026-10" in errors(loose, rows)


def test_previous_totals_are_checked_too(spec, rows):
    spec["controls_previous"] = {"revenue": 90}
    assert errors(spec, rows) == ""
    spec["controls_previous"] = {"revenue": 91}
    assert "previous" in errors(spec, rows)


# ---------- where ----------
def test_where_takes_a_list_and_names_unknown_values(loose, rows):
    loose["metrics"]["revenue"]["where"] = {"region": ["North", "South"]}
    assert errors(loose, rows) == ""
    loose["metrics"]["revenue"]["where"] = {"region": "Nroth"}
    assert "Nroth" in errors(loose, rows)


# ---------- clear messages instead of crashes ----------
@pytest.mark.parametrize("change, named", [
    (lambda s, r: s["metrics"]["revenue"].update(currency=["USD"]), "currency"),
    (lambda s, r: s["metrics"]["revenue"].update(format=["currency"]), "format"),
    (lambda s, r: s["metrics"]["revenue"].update(label=5), "label"),
    (lambda s, r: s["metrics"]["revenue"].update(decimals=200), "decimals"),
    (lambda s, r: s["metrics"]["revenue"].update(decimals=-1), "decimals"),
    (lambda s, r: r[0].update(region=float("nan")), "region"),
    (lambda s, r: r[0].update(region=["North"]), "region"),
    (lambda s, r: s["period"].update(current=[["2026-11"]]), "period"),
    (lambda s, r: s["filters"][0].update(default=["North"]), "North"),
    (lambda s, r: s["sections"][0]["blocks"].append({"type": "bar", "title": "x", "metric": "revenue", "by": "region", "top": -1}), "top"),
    (lambda s, r: s["sections"][0]["blocks"].append({"type": "bar", "title": "x", "metric": "revenue", "by": ["region"]}), "region"),
    (lambda s, r: s["sections"][0]["blocks"].append({"type": ["bar"], "title": "x"}), "type"),
])
def test_wrong_kinds_of_value_get_a_message(loose, rows, change, named):
    change(loose, rows)
    assert named in errors(loose, rows)


@pytest.mark.parametrize("key, value", [("currency", ["USD"]), ("locale", "en-US-US"), ("font", "Inter"),
                                        ("font", {"family": "Bob's Font", "file": None}), ("company", ["Acme"])])
def test_wrong_brand_values_get_a_message(brand, tmp_path, key, value):
    brand[key] = value
    assert key in " ".join(check_brand(brand, tmp_path))


@pytest.mark.parametrize("option", [
    {"series": [{"type": "map", "map": "world", "data": []}]}, {"series": [{"type": "wordCloud", "data": []}]},
    {"series": [{"type": "bar", "data": [1, 2]}]}, {"geo": {"map": "world"}, "series": []}, {}])
def test_custom_charts_that_cannot_be_drawn_fail(loose, rows, option):
    loose["sections"][0]["blocks"].append({"type": "custom", "title": "Mine", "option": option})
    assert "Mine" in errors(loose, rows)


def test_less_than_sign_is_not_html(loose, rows):
    loose["sections"][0]["blocks"].append({"type": "custom", "title": "Mine", "option": {
        "series": [{"type": "pie", "data": [{"name": "<1 day", "value": 1}]}]}})
    assert errors(loose, rows) == ""


def test_adding_percentages_gives_advice(loose, rows):
    loose["metrics"]["rate"] = {"label": "Rate", "type": "sum", "field": "profit", "format": "percent"}
    assert "Rate" in advice(loose, rows)


def test_output_folder_is_created(spec, rows, tmp_path):
    (tmp_path / "s.json").write_text(json.dumps(spec))
    (tmp_path / "d.json").write_text(json.dumps(rows))
    out = tmp_path / "new" / "o.html"
    subprocess.run([sys.executable, SKILL / "scripts" / "build.py", "--spec", tmp_path / "s.json", "--data",
                    tmp_path / "d.json", "--out", out], check=True, capture_output=True)
    assert out.exists()


# ---------- brand ----------
def test_font_names_are_quoted(spec, rows, brand):
    brand["font"]["family"] = "Source Sans 3, system-ui"
    assert "--font:'Source Sans 3',system-ui," in build(spec, rows, brand, SKILL / "brand")


def test_second_colour_too_close_to_the_first_is_not_used_in_charts():
    series = palette("#0B5FFF", "#1A66FF")["light"]["series"]
    assert min(difference(series[0], c)[0] for c in series[1:]) >= 10


def test_zip_holds_only_the_skill(tmp_path, brand):
    import shutil
    skill = tmp_path / "skill"
    shutil.copytree(SKILL, skill, ignore=shutil.ignore_patterns("__pycache__"))
    for name in ("data.json", "dashboard.html", "scripts/notes.csv", "template/data.json"):
        (skill / name).write_text("private@example.com")
    brand["api_key"] = "private@example.com"
    (tmp_path / "b.json").write_text(json.dumps(brand))
    subprocess.run([sys.executable, skill / "scripts" / "make_brand.py", "--brand-json", tmp_path / "b.json",
                    "--out", skill / "out"], check=True, capture_output=True)
    with zipfile.ZipFile(skill / "out" / "acme-dashboards.zip") as z:
        assert not [n for n in z.namelist() if b"private@example.com" in z.read(n)]
        assert not [n for n in z.namelist() if "/out/" in n or n.endswith((".csv", ".html")) and "page.html" not in n]
        assert "acme-dashboards/template/vendor/ECHARTS-LICENSE" in z.namelist()


def test_slug_is_remembered(tmp_path, brand):
    setup(tmp_path, brand, "--slug", "acme-nz")
    skill = unpack(tmp_path, "acme-nz-dashboards")
    (tmp_path / "out" / "acme-nz-dashboards.zip").unlink()
    assert setup(tmp_path, {"accent": "#0A7D4F"}, skill=skill).returncode == 0
    assert (tmp_path / "out" / "acme-nz-dashboards.zip").exists()


def test_company_name_with_dashes_survives_a_second_setup(tmp_path, brand):
    brand["company"] = "A---B"
    setup(tmp_path, brand)
    skill = unpack(tmp_path, "a-b-dashboards")
    setup(tmp_path, {"accent": "#0A7D4F"}, skill=skill)
    with zipfile.ZipFile(tmp_path / "out" / "a-b-dashboards.zip") as z:
        text = z.read("a-b-dashboards/SKILL.md").decode()
    assert text.count("name: a-b-dashboards") == 1 and text.split("\n---\n", 1)[1].strip().startswith("# Brand dashboards")


def test_font_as_plain_text_gets_a_message(tmp_path, brand):
    brand["font"] = "Inter"
    (tmp_path / "f.woff2").write_bytes(b"wOF2")
    done = setup(tmp_path, brand, "--font", tmp_path / "f.woff2")
    assert done.returncode == 1 and "font" in done.stderr and "Traceback" not in done.stderr


# ---------- custom chart safety ----------
PIE = {"series": [{"type": "pie", "data": [{"name": "img src=x", "value": 1}]}]}


@pytest.mark.parametrize("extra", [
    {"baseOption": {"tooltip": {"renderMode": "html"}}}, {"media": []}, {"options": []}, {"timeline": {}},
    {"toolbox": {"feature": {"dataView": {"title": "Data"}}}}, {"somethingNew": {}},
    {"tooltip": {"formatter": "<{b}>"}}, {"tooltip": {"formatter": "< {b}"}}, {"title": {"text": "a <"}}])
def test_custom_chart_cannot_get_around_the_safe_tooltip(loose, rows, extra):
    loose["sections"][0]["blocks"].append({"type": "custom", "title": "Mine", "option": {**PIE, **extra}})
    assert "Mine" in errors(loose, rows)


def test_ordinary_custom_settings_still_work(loose, rows):
    loose["sections"][0]["blocks"].append({"type": "custom", "title": "Mine", "option": {
        **PIE, "tooltip": {"formatter": "{b}: {c}"}, "legend": {"bottom": 0}, "title": {"text": "Orders < 5 days, <= 3 items"}}})
    assert errors(loose, rows) == ""
