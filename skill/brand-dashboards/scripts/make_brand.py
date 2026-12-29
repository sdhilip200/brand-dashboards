"""Turn brand details into a company's own dashboard skill.

    python make_brand.py --brand-json brand.json [--logo logo.svg] [--font font.woff2] [--slug name] --out folder

Writes sample.html, to approve the look, and <name>-dashboards.zip, to install.
Run from a company's skill to change its brand: anything not given stays the same.
"""
import argparse
import json
import re
import shutil
import tempfile
import unicodedata
import zipfile
from pathlib import Path

from build import SKILL, build, load, stop
from check import check_brand

PLACEHOLDER = "Your brand"
DESCRIPTION = (
    "Builds dashboards in the {company} template: the same logo, colours, header, KPI cards, filters, charts and tables "
    "every time, from BigQuery, Snowflake, any other database, or CSV and Excel files. Always use this skill when someone "
    "at {company} asks for a dashboard, KPI report, scorecard, metrics page or a chart page, or wants to replace a Power "
    "BI, Tableau or Looker report, even if they do not mention the template or the brand.")


def make_slug(company, chosen):
    text = unicodedata.normalize("NFKD", chosen or company).encode("ascii", "ignore").decode().lower()
    slug = re.sub(r"[^a-z0-9]+", "-", text).strip("-")[:53].strip("-")
    if not slug or "claude" in slug or "anthropic" in slug:
        raise SystemExit(f"'{chosen or company}' cannot be used as a skill name. Add --slug with a short name in "
                         "plain letters, without 'claude' or 'anthropic'. The company name on dashboards stays the same.")
    return f"{slug}-dashboards"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Create a company's dashboard skill.")
    parser.add_argument("--brand-json", required=True)
    parser.add_argument("--logo")
    parser.add_argument("--font")
    parser.add_argument("--slug")
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    brand = load(SKILL / "brand" / "brand.json")
    if brand["company"] == PLACEHOLDER:
        brand.update(company="", logo=None)
    given = load(args.brand_json)
    if not isinstance(given, dict):
        stop(args.brand_json, ["It must be a JSON object."])
    brand.update(given)

    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp) / "brand"
        shutil.copytree(SKILL / "brand", folder)
        for source, name in ((args.logo, "logo"), (args.font, "font")):
            if not source:
                continue
            if not Path(source).is_file():
                raise SystemExit(f"Could not find the {name} file: {source}")
            target = name + Path(source).suffix.lower()
            shutil.copyfile(source, folder / target)
            if name == "logo":
                brand["logo"] = target
            else:
                brand["font"] = {**(brand.get("font") or {}), "file": target}
        errors = check_brand(brand, folder)
        if errors:
            stop(args.brand_json, errors)
        slug = make_slug(brand["company"], args.slug)
        keep = {"brand.json", brand.get("logo"), brand["font"].get("file")}
        for path in folder.iterdir():
            if path.name not in keep:
                path.unlink()
        (folder / "brand.json").write_text(json.dumps(brand, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        sample = load(SKILL / "template" / "sample.json")
        (out / "sample.html").write_text(build(sample["spec"], sample["rows"], brand, folder), encoding="utf-8")

        body = (SKILL / "SKILL.md").read_text(encoding="utf-8").split("---", 2)[2]
        description = json.dumps(DESCRIPTION.format(company=brand["company"]), ensure_ascii=False)
        with zipfile.ZipFile(out / f"{slug}.zip", "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr(f"{slug}/SKILL.md", f"---\nname: {slug}\ndescription: {description}\n---{body}")
            for path in sorted(SKILL.rglob("*")):
                inside = path.relative_to(SKILL)
                hidden = any(part.startswith(".") or part == "__pycache__" for part in inside.parts)
                if path.is_file() and not hidden and inside.parts[0] != "brand" and inside.name != "SKILL.md":
                    archive.write(path, f"{slug}/{inside.as_posix()}")
            for path in sorted(folder.iterdir()):
                archive.write(path, f"{slug}/brand/{path.name}")
    print(f"Look at this first: {out / 'sample.html'}")
    print(f"Install after approval: {out / f'{slug}.zip'}")


if __name__ == "__main__":
    main()
