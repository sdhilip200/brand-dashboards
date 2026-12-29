"""Build one HTML dashboard from settings, data and a brand.

    python build.py --spec spec.json --data data.json --out dashboard.html [--brand brand_folder]
"""
import argparse
import base64
import html
import json
import re
import sys
from pathlib import Path

from check import check_brand, check_spec, currency_field, used_fields
from colors import palette

SKILL = Path(__file__).resolve().parents[1]
TEMPLATE = SKILL / "template"
TYPES = {".svg": "image/svg+xml", ".png": "image/png", ".woff2": "font/woff2", ".woff": "font/woff",
         ".ttf": "font/ttf", ".otf": "font/otf"}


def _json(value):
    """JSON that is safe inside a <script> tag."""
    text = json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    for char in "<>&\u2028\u2029":
        text = text.replace(char, f"\\u{ord(char):04x}")
    return text


def _data_uri(path):
    return f"data:{TYPES[path.suffix.lower()]};base64,{base64.b64encode(path.read_bytes()).decode()}"


def _variables(colours):
    pairs = [(k.replace("_", "-"), v) for k, v in colours.items() if k != "series"]
    pairs += [(f"series-{i}", c) for i, c in enumerate(colours["series"], 1)]
    return "".join(f"--{k}:{v};" for k, v in pairs)


def build(spec, rows, brand, brand_dir):
    """Return the finished page. Check the inputs first."""
    colours = palette(brand["accent"], brand.get("accent2"))
    spec = {**spec, "currency_field": currency_field(spec, rows)}
    keep = used_fields(spec)
    rows = [{k: v for k, v in row.items() if k in keep} for row in rows]
    font = brand["font"]
    generic = ("system-ui", "sans-serif", "serif", "monospace", "ui-sans-serif", "ui-serif", "ui-monospace", "ui-rounded")
    names = [n.strip() for n in font["family"].split(",") if n.strip()]
    face, family = "", ",".join(n if n in generic else f"'{n}'" for n in names)
    if font.get("file"):
        face = f"@font-face{{font-family:'Brand';src:url({_data_uri(Path(brand_dir) / font['file'])});font-weight:100 900}}"
        family = f"'Brand',{family}"
    css = (f"{face}:root{{--font:{family},system-ui,-apple-system,'Segoe UI',sans-serif;--brand:{brand['accent']};"
           f"color-scheme:light;{_variables(colours['light'])}}}"
           f":root[data-theme=dark]{{color-scheme:dark;{_variables(colours['dark'])}}}")
    company = html.escape(brand["company"])
    logo = (f'<img class="logo" alt="{company}" src="{_data_uri(Path(brand_dir) / brand["logo"])}">'
            if brand.get("logo") else f'<span class="wordmark">{company}</span>')
    parts = {
        "LANG": html.escape(brand["locale"]), "TITLE": html.escape(spec["title"]), "COMPANY": company, "LOGO": logo,
        "ABOUT": html.escape(f"{spec['title'][:200]}: a {brand['company'][:80]} dashboard with key figures, charts and tables. "
                             "Choose filters to update every figure."),
        "BRAND_CSS": css, "STYLE": (TEMPLATE / "style.css").read_text(encoding="utf-8"),
        "DATA": _json({"spec": spec, "rows": rows, "brand": {k: brand.get(k) for k in
                                                          ("company", "locale", "currency", "theme")}}),
        "ECHARTS": (TEMPLATE / "vendor" / "echarts.min.js").read_text(encoding="utf-8"),
        "METRICS": (TEMPLATE / "metrics.js").read_text(encoding="utf-8"),
        "APP": (TEMPLATE / "app.js").read_text(encoding="utf-8"),
    }
    page = (TEMPLATE / "page.html").read_text(encoding="utf-8")
    return re.sub(r"\{\{(\w+)\}\}", lambda m: parts[m[1]], page)


def _no_nan(name):
    raise ValueError(f"it contains {name}. Use null for missing values.")


def load(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"), parse_constant=_no_nan)
    except OSError as problem:
        raise SystemExit(f"Could not read {path}: {problem.strerror}")
    except ValueError as problem:
        raise SystemExit(f"{path} is not valid JSON: {problem}")


def stop(name, errors):
    raise SystemExit("\n".join([f"Not built. Fix these in {name}:"] + [f"- {e}" for e in errors]))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build a dashboard.")
    parser.add_argument("--spec", required=True)
    parser.add_argument("--data", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--brand", default=SKILL / "brand")
    args = parser.parse_args(argv)
    brand = load(Path(args.brand) / "brand.json")
    errors = check_brand(brand, args.brand)
    if errors:
        stop("brand.json", errors)
    spec, rows = load(args.spec), load(args.data)
    errors, advice = check_spec(spec, rows, brand["currency"])
    if errors:
        stop(f"{args.spec} or {args.data}", errors)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(build(spec, rows, brand, args.brand), encoding="utf-8")
    print(f"Built {args.out}")
    controls = spec.get("controls") or {}
    if controls:
        print(f"Totals match the source for: {', '.join(spec['metrics'][k]['label'] for k in controls)}")
    for line in advice:
        print(f"Suggestion: {line}")


if __name__ == "__main__":
    main()
