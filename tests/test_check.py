import pytest
from check import check_brand, check_spec, total


def errors(spec, rows):
    return " | ".join(check_spec(spec, rows)[0])


def advice(spec, rows):
    return " | ".join(check_spec(spec, rows)[1])


def test_good_spec_has_no_errors_or_advice(spec, rows):
    assert check_spec(spec, rows) == ([], [])


@pytest.mark.parametrize("change, named", [
    (lambda s: s["sections"][0]["blocks"][0]["metrics"].append("profitt"), "profitt"),
    (lambda s: s["metrics"]["revenue"].update(field="revenu"), "revenu"),
    (lambda s: s["sections"][0]["blocks"][1].update(type="pie"), "pie"),
    (lambda s: s["sections"][0]["blocks"][1].update(width="wide"), "wide"),
    (lambda s: s["sections"][0]["blocks"][1].update(by="week"), "week"),
    (lambda s: s["filters"][0].update(field="city"), "city"),
    (lambda s: s["metrics"]["revenue"].update(format="money"), "money"),
    (lambda s: s["metrics"]["revenue"].update(good="higher"), "higher"),
    (lambda s: s["metrics"]["revenue"].update(currency="RUPEE"), "RUPEE"),
    (lambda s: s["controls"].update(sales=1), "sales"),
    (lambda s: s["period"].update(current=["2027-01"]), "2027-01"),
    (lambda s: s.update(as_of="30/11/2026"), "30/11/2026"),
    (lambda s: s.pop("source"), "source"),
    (lambda s: s.pop("title"), "title"),
    (lambda s: s.update(sections=[]), "sections"),
    (lambda s: s["sections"][0]["blocks"].append({"type": "stacked", "title": "x", "metric": "revenue", "by": "month"}), "split"),
    (lambda s: s["sections"][0]["blocks"].append({"type": "stacked", "title": "x", "metric": "margin", "by": "month", "split": "region"}), "margin"),
    (lambda s: s["sections"][0].update(blocks="kpis"), "blocks"),
    (lambda s: s["metrics"].update(revenue="revenue"), "revenue"),
])
def test_mistakes_are_named(spec, rows, change, named):
    change(spec)
    assert named in errors(spec, rows)


def test_totals_that_do_not_match_the_source_fail(spec, rows):
    spec["controls"]["revenue"] = 100
    message = errors(spec, rows)
    assert "100" in message and "99" in message


def test_tiny_rounding_difference_passes(spec, rows):
    spec["controls"]["revenue"] = 99.005
    assert errors(spec, rows) == ""


def test_text_in_a_number_column_fails(spec, rows):
    rows[0]["revenue"] = "1,250"
    assert "1,250" in errors(spec, rows)


def test_not_a_number_fails(spec, rows):
    rows[0]["revenue"] = float("nan")
    assert "revenue" in errors(spec, rows)


def test_different_currencies_are_never_added(spec, rows):
    for i, row in enumerate(rows):
        row["currency"] = "USD" if i % 2 else "INR"
    message = errors(spec, rows)
    assert "INR" in message and "USD" in message
    del spec["controls"]
    spec["metrics"]["revenue"].update(where={"currency": "INR"}, currency="INR")
    spec["metrics"]["margin"].update(where={"currency": "INR"})
    assert errors(spec, rows) == ""


def test_currency_filter_that_is_always_on_is_allowed(spec, rows):
    for i, row in enumerate(rows):
        row["currency"] = "USD" if i % 2 else "INR"
    del spec["controls"]
    spec["filters"].append({"field": "currency", "label": "Currency", "default": "USD", "all": False})
    assert errors(spec, rows) == ""


@pytest.mark.parametrize("option", [
    {"tooltip": {"formatter": "function(p){return p}"}},
    {"series": [{"type": "bar", "symbol": "image://https://x.example/a.png"}]},
    {"title": {"link": "javascript:alert(1)"}},
    {"tooltip": {"formatter": "<img src=x onerror=alert(1)>"}},
    {"title": {"text": "Hi", "link": "java\tscript:alert(1)"}},
    {"title": {"text": "Hi", "sublink": "java\nscript:alert(1)"}},
    {"title": {"text": "Hi", "link": "\\\\host\\share"}},
    {"title": {"text": "Hi", "link": "page.html"}},
    {"series": [{"type": "treemap", "data": [{"name": "a", "value": 1, "link": "x"}]}]},
    {"series": [{"type": "bar", "symbol": "\\\\host\\a.png"}]},
    {"series": [{"type": "bar", "symbol": "ima\tge:x"}]},
])
def test_unsafe_custom_chart_fails(spec, rows, option):
    spec["sections"][0]["blocks"].append({"type": "custom", "title": "Mine", "option": option})
    assert "Mine" in errors(spec, rows)


def test_plain_custom_chart_passes(spec, rows):
    spec["sections"][0]["blocks"].append({"type": "custom", "title": "Mine", "option": {"series": [{"type": "pie", "data": [{"name": "a", "value": 1}]}]}})
    assert errors(spec, rows) == ""


def test_many_kpis_give_advice_not_an_error(spec, rows):
    spec["sections"][0]["blocks"][0]["metrics"] = ["revenue", "margin"] * 6
    assert errors(spec, rows) == ""
    assert "12" in advice(spec, rows)


def test_personal_columns_missing_controls_and_many_rows_give_advice(spec, rows):
    spec["sections"][0]["blocks"][2]["by"] = ["customer_email"]
    for row in rows:
        row["customer_email"] = "a@example.com"
    del spec["controls"]
    text = advice(spec, rows * 2000)
    assert errors(spec, rows) == ""
    assert "customer_email" in text and "8,000" in text and "Revenue" in text


def test_total_uses_the_current_period_and_real_ratios(spec, rows):
    assert total(spec["metrics"]["revenue"], rows[2:]) == 99
    assert total(spec["metrics"]["margin"], rows[2:]) == pytest.approx(40 / 99)
    assert total(spec["metrics"]["margin"], []) is None


SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 9 9">{}</svg>'


def test_good_brand_and_logo(brand, tmp_path):
    (tmp_path / "logo.svg").write_text(SVG.format('<path d="M0 0h9v9z"/>'))
    brand["logo"] = "logo.svg"
    assert check_brand(brand, tmp_path) == []


@pytest.mark.parametrize("bad", [
    "<script>1</script>", '<path onload="x()"/>', '<a href="javascript:x"/>', "<foreignObject/>",
    '<image href="https://x.example/a.png"/>', "<style>@import url(https://x.example)</style>"])
def test_unsafe_logo_fails(brand, tmp_path, bad):
    (tmp_path / "logo.svg").write_text(SVG.format(bad))
    brand["logo"] = "logo.svg"
    assert "logo" in " ".join(check_brand(brand, tmp_path)).lower()


@pytest.mark.parametrize("key, value", [
    ("accent", "blue"), ("currency", "XXQ"), ("locale", "english!"), ("theme", "blue"), ("logo", "missing.svg"),
    ("logo", "../secret.svg"), ("font", {"family": "x;} body{display:none", "file": None}), ("company", "")])
def test_bad_brand_values_are_named(brand, tmp_path, key, value):
    brand[key] = value
    assert key in " ".join(check_brand(brand, tmp_path)).lower()


def test_linked_logo_is_refused(brand, tmp_path):
    folder = tmp_path / "brand"
    folder.mkdir()
    (tmp_path / "private.png").write_bytes(b"\x89PNG\r\n\x1a\nsecret")
    (folder / "logo.png").symlink_to(tmp_path / "private.png")
    brand["logo"] = "logo.png"
    assert "logo" in " ".join(check_brand(brand, folder))


@pytest.mark.parametrize("key, name", [("logo", "logo.png"), ("font", "font.woff2")])
def test_file_must_be_what_its_name_says(brand, tmp_path, key, name):
    (tmp_path / name).write_text("PASSWORD=1")
    brand[key] = name if key == "logo" else {"family": "Inter", "file": name}
    assert key in " ".join(check_brand(brand, tmp_path))
