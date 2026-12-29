import json
import re
import subprocess
import sys
import zipfile

import pytest
from conftest import SKILL

LOGO = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 9 9"><path d="M0 0h9v9z"/></svg>'


def setup(tmp_path, brand, *extra, skill=SKILL):
    (tmp_path / "b.json").write_text(json.dumps(brand))
    (tmp_path / "mark.svg").write_text(LOGO)
    return subprocess.run([sys.executable, skill / "scripts" / "make_brand.py", "--brand-json", tmp_path / "b.json",
                           "--out", tmp_path / "out", *extra], capture_output=True, text=True)


def unpack(tmp_path, slug):
    with zipfile.ZipFile(tmp_path / "out" / f"{slug}.zip") as z:
        assert {n.split("/")[0] for n in z.namelist()} == {slug}
        assert not [n for n in z.namelist() if "__pycache__" in n or ".DS_Store" in n]
        z.extractall(tmp_path / "unzipped")
    return tmp_path / "unzipped" / slug


def test_company_zip_is_a_working_skill(tmp_path, brand, spec, rows):
    brand.update(company="Acme & Sons Ltd", accent="#C2410C")
    done = setup(tmp_path, brand, "--logo", tmp_path / "mark.svg")
    assert done.returncode == 0, done.stderr
    assert "Acme &amp; Sons" in (tmp_path / "out" / "sample.html").read_text()
    skill = unpack(tmp_path, "acme-sons-ltd-dashboards")
    head = (skill / "SKILL.md").read_text().split("---")[1]
    assert re.search(r"^name: acme-sons-ltd-dashboards$", head, re.M)
    description = re.search(r"^description: (.+)$", head, re.M)[1]
    assert "Acme & Sons Ltd" in description and len(description) <= 1024
    (tmp_path / "s.json").write_text(json.dumps(spec))
    (tmp_path / "d.json").write_text(json.dumps(rows))
    subprocess.run([sys.executable, skill / "scripts" / "build.py", "--spec", tmp_path / "s.json", "--data",
                    tmp_path / "d.json", "--out", tmp_path / "o.html"], check=True, capture_output=True)
    page = (tmp_path / "o.html").read_text()
    assert "#c2410c" in page and "data:image/svg+xml" in page


@pytest.mark.parametrize("company", ["Claude Co", "日本食品", "Anthropic Fans"])
def test_names_that_cannot_be_a_skill_name_need_a_slug(tmp_path, brand, company):
    brand["company"] = company
    done = setup(tmp_path, brand)
    assert done.returncode == 1 and "--slug" in done.stderr
    assert setup(tmp_path, brand, "--slug", "my-shop").returncode == 0
    assert (tmp_path / "out" / "my-shop-dashboards.zip").exists()


def test_very_long_company_name_still_fits(tmp_path, brand):
    brand["company"] = "The Very Long Established Trading Company of Somewhere Far Away Limited"
    assert setup(tmp_path, brand).returncode == 0
    assert len(next((tmp_path / "out").glob("*.zip")).stem) <= 64


def test_tricky_company_name_cannot_break_the_skill_header(tmp_path, brand):
    brand["company"] = 'Evil: "Co"\n---\nname: x'
    done = setup(tmp_path, brand)
    assert done.returncode == 1 and "company" in done.stderr


def test_changing_an_existing_brand_keeps_the_rest(tmp_path, brand):
    brand.update(company="Acme", accent="#C2410C", currency="AED")
    setup(tmp_path, brand, "--logo", tmp_path / "mark.svg")
    skill = unpack(tmp_path, "acme-dashboards")
    done = setup(tmp_path, {"accent": "#0A7D4F"}, skill=skill)
    assert done.returncode == 0, done.stderr
    with zipfile.ZipFile(tmp_path / "out" / "acme-dashboards.zip") as z:
        new = json.loads(z.read("acme-dashboards/brand/brand.json"))
        assert "acme-dashboards/brand/logo.svg" in z.namelist()
    assert (new["company"], new["accent"], new["currency"], new["logo"]) == ("Acme", "#0A7D4F", "AED", "logo.svg")


def test_first_setup_does_not_inherit_the_placeholder_logo(tmp_path, brand):
    del brand["logo"]
    assert setup(tmp_path, brand).returncode == 0
    with zipfile.ZipFile(tmp_path / "out" / "acme-dashboards.zip") as z:
        assert json.loads(z.read("acme-dashboards/brand/brand.json"))["logo"] is None


def test_bad_brand_makes_no_zip(tmp_path, brand):
    brand["accent"] = "blue"
    done = setup(tmp_path, brand)
    assert done.returncode == 1 and "blue" in done.stderr
    assert not (tmp_path / "out").exists()
