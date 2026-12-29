"""Dashboards from one company match, and brands differ only in brand values."""
import json
import re

import pytest
from check import check_spec
from conftest import ROOT, SKILL

FOLDER = ROOT / "examples" / "dashboards"
SETS = ("sales", "subscriptions", "operations")
BRANDS = ("harbour-foods", "volt-logistics")


def parts(name, brand):
    page = (FOLDER / f"{name}-{brand}.html").read_text(encoding="utf-8")
    styles = re.findall(r"<style>(.*?)</style>", page, re.S)
    code = re.findall(r"<script>(.*?)</script>", page, re.S)
    logo = re.search(r'<img class="logo"[^>]*>', page)[0]
    return {"brand": styles[0], "styles": styles[1], "code": code, "logo": logo}


@pytest.mark.parametrize("brand", BRANDS)
def test_one_company_always_gets_the_same_look(brand):
    first, *others = (parts(name, brand) for name in SETS)
    assert all(first == other for other in others)


def test_brands_share_the_template_but_not_the_brand():
    a, b = (parts("sales", brand) for brand in BRANDS)
    assert a["styles"] == b["styles"] and a["code"] == b["code"]
    assert a["brand"] != b["brand"] and a["logo"] != b["logo"]


def test_the_example_in_the_guide_is_valid():
    blocks = re.findall(r"```json\n(.*?)```", (SKILL / "references" / "build.md").read_text(), re.S)
    rows, spec = (json.loads(b) for b in blocks[:2])
    assert check_spec(spec, rows)[0] == []


def test_skill_header_is_within_limits():
    head = (SKILL / "SKILL.md").read_text().split("---")[1]
    assert re.search(r"^name: [a-z0-9-]{1,64}$", head, re.M)
    description = re.search(r"^description: (.+)$", head, re.M)[1]
    assert len(description) <= 1024 and "<" not in description and ": " not in description
