"""Open real dashboards in a browser."""
import pytest
from build import build
from check import check_spec
from conftest import SKILL
from playwright.sync_api import sync_playwright


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


@pytest.fixture
def full(spec):
    spec["metrics"]["buyers"] = {"label": "Buyers", "type": "fixed", "value": 412, "previous": 398, "format": "number",
                                 "good": "up", "definition": "Unique buyers"}
    spec["sections"][0]["blocks"] = [
        {"type": "kpis", "metrics": ["revenue", "margin", "buyers"]},
        {"type": "line", "title": "Trend", "metric": "revenue", "by": "month", "width": "full"},
        {"type": "bar", "title": "Ranking", "metric": "revenue", "by": "region"},
        {"type": "compare", "title": "Change", "metric": "revenue", "by": "region"},
        {"type": "stacked", "title": "Mix", "metric": "revenue", "by": "month", "split": "region"},
        {"type": "custom", "title": "Mine", "option": {"series": [{"type": "pie", "data": [{"name": "a", "value": 1}]}]}},
        {"type": "table", "title": "Detail", "by": ["region"], "metrics": ["revenue", "margin"]}]
    return spec


@pytest.fixture
def show(browser, brand, tmp_path):
    pages = []

    def _show(spec, rows, width=1280, **context):
        assert check_spec(spec, rows)[0] == []
        file = tmp_path / "d.html"
        file.write_text(build(spec, rows, brand, SKILL / "brand"), encoding="utf-8")
        page = browser.new_context(viewport={"width": width, "height": 900}, **context).new_page()
        page.set_default_timeout(4000)
        page.problems = []
        page.on("console", lambda m: page.problems.append(m.text) if m.type in ("error", "warning") else None)
        page.on("pageerror", lambda e: page.problems.append(str(e)))
        page.on("request", lambda r: page.problems.append(r.url) if r.url.startswith("http") else None)
        page.goto(file.as_uri())
        pages.append(page)
        return page

    yield _show
    for page in pages:
        assert page.problems == []
        page.context.close()


@pytest.mark.parametrize("width", [390, 1280])
@pytest.mark.parametrize("count", [1, 4, 13])
def test_any_number_of_kpis_fits(show, full, rows, width, count):
    full["sections"][0]["blocks"][0]["metrics"] = (["revenue", "margin", "buyers"] * 5)[:count]
    page = show(full, rows, width)
    assert page.locator(".kpi").count() == count
    assert page.evaluate("document.documentElement.scrollWidth") <= width


def test_every_block_is_drawn(show, full, rows):
    page = show(full, rows)
    assert page.locator(".chart svg").count() == 5
    assert page.locator(".kpi-value").all_inner_texts() == ["$99", "40.4%", "412"]
    assert "▲" in page.locator(".kpi").nth(0).inner_text()
    assert page.locator("footer").inner_text().count("Profit / revenue") == 1


def test_header_shows_date_and_source(show, full, rows):
    text = show(full, rows).locator("header").inner_text()
    assert "Nov 30, 2026" in text and "BigQuery sales.orders" in text


def test_filter_updates_everything(show, full, rows):
    page = show(full, rows)
    page.get_by_label("Region").select_option(label="South")
    assert page.locator(".kpi-value").all_inner_texts()[:2] == ["$39", "25.6%"]
    assert page.locator(".kpi").nth(2).inner_text().count("Not filtered") == 1
    assert page.locator("table.detail tbody tr").count() == 1
    page.get_by_role("button", name="Reset").click()
    assert page.locator(".kpi-value").first.inner_text() == "$99"


def test_no_matching_rows_says_so(show, full, rows):
    full["filters"].append({"field": "month", "label": "Month"})
    full["period"] = None
    del full["controls"]
    full["sections"][0]["blocks"] = [b for b in full["sections"][0]["blocks"] if b["type"] != "compare"]
    rows[:] = [r for r in rows if not (r["region"] == "South" and r["month"] == "2026-11")]
    page = show(full, rows)
    page.get_by_label("Region").select_option(label="South")
    page.get_by_label("Month").select_option(label="Nov 2026")
    assert page.locator(".kpi-value").first.inner_text() == "–"
    assert page.locator(".empty:visible").count() == 4


def test_theme_button_changes_the_charts(show, full, rows):
    page = show(full, rows, color_scheme="light")
    before = page.locator(".chart svg").first.inner_html()
    page.get_by_role("button", name="Dark mode").click()
    assert page.locator("html").get_attribute("data-theme") == "dark"
    assert page.locator(".chart svg").first.inner_html() != before


def test_dark_system_setting_is_followed_and_fixed_theme_has_no_button(show, full, rows, brand):
    assert show(full, rows, color_scheme="dark").locator("html").get_attribute("data-theme") == "dark"
    brand["theme"] = "light"
    page = show(full, rows, color_scheme="dark")
    assert page.locator("html").get_attribute("data-theme") == "light"
    assert not page.locator("#theme").is_visible()


def test_table_sorts_from_the_keyboard(show, full, rows):
    page = show(full, rows)
    first = page.locator("table.detail tbody tr").first
    assert "North" in first.inner_text()
    page.locator("table.detail").get_by_role("button", name="Revenue").focus()
    page.keyboard.press("Enter")
    page.keyboard.press("Enter")
    assert "South" in first.inner_text()
    assert page.locator("table.detail th[aria-sort=ascending]").count() == 1


def test_printing_hides_controls(show, full, rows):
    page = show(full, rows)
    page.emulate_media(media="print")
    assert not page.locator("#filters").is_visible()
    assert not page.locator("#theme").is_visible()


def test_charts_have_text_for_screen_readers(show, full, rows):
    page = show(full, rows)
    label = page.locator(".chart").nth(1).get_attribute("aria-label")
    assert "Ranking" in label and "North" in label and "$60" in label


def test_sample_data_is_labelled(show, full, rows):
    assert not show(full, rows).locator("#sample").is_visible()
    full["sample_data"] = True
    assert "made up" in show(full, rows).locator("#sample").inner_text()


def test_html_in_data_is_shown_as_text(show, full, rows):
    rows[2]["region"] = "<img src=x onerror=document.title='hacked'>"
    page = show(full, rows)
    page.locator(".chart").nth(1).hover()
    page.wait_for_timeout(300)
    assert page.title() == "Sales | Acme"
    assert page.locator("main img").count() == 0


def test_many_categories_are_folded_not_dropped(show, full, rows):
    many = [{"month": "2026-11", "region": f"R{i:02}", "revenue": 1, "profit": 1} for i in range(30)]
    del full["controls"]
    page = show(full, rows + many)
    assert "Other" in page.locator(".chart").nth(1).get_attribute("aria-label")


@pytest.mark.parametrize("count, rows_expected", [(4, 1), (5, 1), (6, 2), (8, 2), (9, 3)])
def test_kpi_rows_are_even(show, full, rows, count, rows_expected):
    full["sections"][0]["blocks"][0]["metrics"] = (["revenue", "margin", "buyers"] * 3)[:count]
    tops = show(full, rows).evaluate("[...document.querySelectorAll('.kpi')].map(k => Math.round(k.getBoundingClientRect().top))")
    assert len(set(tops)) == rows_expected
    assert len({tops.count(t) for t in tops}) == 1
