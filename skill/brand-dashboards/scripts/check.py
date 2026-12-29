"""Check brand, settings and data before a dashboard is built.

Errors stop the build: broken settings, unsafe content, or totals that do not match the source.
Advice never does: it is best practice, and the user's choice wins.
"""
import json
import math
import re
from datetime import date
from pathlib import Path

from colors import palette

BLOCKS = ("kpis", "line", "bar", "compare", "stacked", "table", "custom")
CURRENCIES = set("""AED AFN ALL AMD ANG AOA ARS AUD AWG AZN BAM BBD BDT BGN BHD BIF BMD BND BOB BRL BSD BTN BWP BYN
BZD CAD CDF CHF CLP CNY COP CRC CUP CVE CZK DJF DKK DOP DZD EGP ERN ETB EUR FJD FKP GBP GEL GHS GIP GMD GNF GTQ GYD
HKD HNL HTG HUF IDR ILS INR IQD IRR ISK JMD JOD JPY KES KGS KHR KMF KPW KRW KWD KYD KZT LAK LBP LKR LRD LSL LYD MAD
MDL MGA MKD MMK MNT MOP MRU MUR MVR MWK MXN MYR MZN NAD NGN NIO NOK NPR NZD OMR PAB PEN PGK PHP PKR PLN PYG QAR RON
RSD RUB RWF SAR SBD SCR SDG SEK SGD SHP SLE SOS SRD SSP STN SVC SYP SZL THB TJS TMT TND TOP TRY TTD TWD TZS UAH UGX
USD UYU UZS VED VES VND VUV WST XAF XCD XCG XOF XPF YER ZAR ZMW ZWG""".split())
UNSAFE_SVG = re.compile(r"<\s*script|\son\w+\s*=|javascript:|<\s*foreignObject|<!ENTITY|@import|"
                        r"(?:href|src)\s*=\s*[\"']?\s*(?!#|data:image/|[\"'])\S|url\(\s*[\"']?(?!#|data:image/)", re.I)
# Matched after removing spaces and control characters and turning \\ into /, as browsers do with addresses.
UNSAFE_OPTION = re.compile(r"function\(|=>|javascript:|data:|https?:|//|<|image:", re.I)
LINK_KEYS = {"link", "sublink"}
SIGNATURES = {".png": (b"\x89PNG\r\n\x1a\n",), ".woff2": (b"wOF2",), ".woff": (b"wOFF",),
              ".ttf": (b"\x00\x01\x00\x00", b"true"), ".otf": (b"OTTO",)}
PERSONAL = re.compile(r"e-?mail|phone|mobile|passport|aadhaar|\bssn\b|\bpan\b|national_?id|tax_?id|birth|\bdob\b|"
                      r"address|first_?name|last_?name|full_?name|customer_?name|card_?number|iban", re.I)


def show(number):
    return f"{number:,.4f}".rstrip("0").rstrip(".")


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def check_brand(brand, folder):
    """Return a list of problems with a brand.json."""
    if not isinstance(brand, dict):
        return ["brand.json must be a JSON object."]
    errors = []
    if not isinstance(brand.get("company"), str) or not brand["company"].strip():
        errors.append("company: add the company name.")
    elif re.search(r"[<>\x00-\x1f\x7f]", brand["company"]) or len(brand["company"]) > 120:
        errors.append("company: use a plain name on one line, up to 120 characters, without < or >.")
    for key in ("accent", "accent2"):
        if key == "accent" or brand.get(key):
            try:
                palette(brand.get(key), None)
            except ValueError as problem:
                errors.append(f"{key}: {problem}")
    if brand.get("currency") not in CURRENCIES:
        errors.append(f"currency: '{brand.get('currency')}' is not a currency code. Use one like USD, EUR or INR.")
    if not re.fullmatch(r"[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})*", str(brand.get("locale"))):
        errors.append(f"locale: '{brand.get('locale')}' is not a locale. Use one like en-US, en-IN or de-DE.")
    if brand.get("theme") not in ("auto", "light", "dark"):
        errors.append("theme: use auto, light or dark.")
    font = brand.get("font")
    if not isinstance(font, dict) or not re.fullmatch(r"[\w \-,']+", str(font.get("family", ""))):
        errors.append("font: 'family' may only contain letters, numbers, spaces, commas and hyphens.")
        font = {}
    if font.get("file"):
        errors += _check_file("font", font["file"], folder, (".woff2", ".woff", ".ttf", ".otf"), 2_000_000)
    if brand.get("logo"):
        problems = _check_file("logo", brand["logo"], folder, (".svg", ".png"), 500_000)
        path = Path(folder) / str(brand["logo"])
        if not problems and path.suffix.lower() == ".svg":
            text = path.read_text(encoding="utf-8", errors="replace")
            if "<svg" not in text or UNSAFE_SVG.search(text):
                problems.append("logo: this SVG contains scripts or outside links. Export a plain SVG or use a PNG.")
        errors += problems
    return errors


def _check_file(key, name, folder, types, limit):
    path = Path(folder) / str(name)
    if Path(str(name)).name != str(name):
        return [f"{key}: '{name}' must be a file name inside the brand folder."]
    if path.suffix.lower() not in types:
        return [f"{key}: '{name}' must be one of {', '.join(types)}."]
    if not path.is_file():
        return [f"{key}: '{name}' was not found."]
    if path.is_symlink() or path.resolve().parent != Path(folder).resolve():
        return [f"{key}: '{name}' is a link to another file. Copy the real file into the brand folder."]
    if path.stat().st_size > limit:
        return [f"{key}: '{name}' is larger than {limit // 1000:,} KB."]
    signatures = SIGNATURES.get(path.suffix.lower())
    if signatures and not path.read_bytes().startswith(signatures):
        return [f"{key}: '{name}' is not a real {path.suffix.lower()[1:].upper()} file."]
    return []


def matching(metric, rows):
    where = metric.get("where") or {}
    return [r for r in rows if all(r.get(k) == v for k, v in where.items())]


def total(metric, rows):
    """The metric's value over these rows, or None. Must agree with value() in template/metrics.js."""
    if metric["type"] == "fixed":
        return metric.get("value")
    rows = matching(metric, rows)

    def add(field):
        found = [r[field] for r in rows if r.get(field) is not None]
        return sum(found) if found else None

    if metric["type"] == "sum":
        return add(metric["field"])
    top, bottom = add(metric["num"]), add(metric["den"])
    return None if top is None or not bottom else top / bottom


def used_fields(spec):
    """Every data column the dashboard needs. Anything else is left out of the file."""
    fields = {f["field"] for f in spec.get("filters") or []}
    if spec.get("period"):
        fields.add(spec["period"]["field"])
    for metric in spec["metrics"].values():
        fields |= {metric[k] for k in ("field", "num", "den") if metric.get(k)} | set(metric.get("where") or {})
    for block in blocks(spec):
        by = block.get("by") or []
        fields |= set([by] if isinstance(by, str) else by) | ({block["split"]} if block.get("split") else set())
    return fields


def blocks(spec):
    return [b for s in spec["sections"] for b in s["blocks"]]


def check_spec(spec, rows):
    """Return (errors, advice)."""
    errors = _check_shape(spec, rows)
    if errors:
        return errors, []
    columns = set().union(*(r.keys() for r in rows)) if rows else set()
    errors += _check_metrics(spec, columns)
    errors += _check_period_and_filters(spec, rows, columns)
    for number, block in enumerate(blocks(spec), 1):
        errors += _check_block(spec, block, f"Block {number} ({block.get('title') or block.get('type')})", columns)
    if errors:
        return errors, []
    errors += _check_numbers(spec, rows) or _check_currencies(spec, rows) or _check_controls(spec, rows)
    return errors, [] if errors else _advice(spec, rows)


def _check_shape(spec, rows):
    if not isinstance(spec, dict):
        return ["The settings must be a JSON object."]
    errors = [f"{key}: add this, it appears on every dashboard." for key in ("title", "as_of", "source")
              if not isinstance(spec.get(key), str) or not spec[key].strip()]
    if not errors:
        try:
            if date.fromisoformat(spec["as_of"]).isoformat() != spec["as_of"]:
                raise ValueError
        except ValueError:
            errors.append(f"as_of: '{spec['as_of']}' must be a date like 2026-11-30.")
    metrics = spec.get("metrics")
    if not isinstance(metrics, dict) or not metrics:
        errors.append("metrics: add at least one metric.")
    else:
        errors += [f"Metric '{k}' must be a JSON object." for k, m in metrics.items() if not isinstance(m, dict)]
        errors += [f"Metric '{k}': 'where' must be a JSON object." for k, m in metrics.items()
                   if isinstance(m, dict) and not isinstance(m.get("where") or {}, dict)]
    sections = spec.get("sections")
    if not isinstance(sections, list) or not sections:
        errors.append("sections: add at least one section.")
    else:
        errors += [f"Section {i}: 'blocks' must be a list of blocks." for i, s in enumerate(sections, 1)
                   if not isinstance(s, dict) or not isinstance(s.get("blocks"), list)
                   or not all(isinstance(b, dict) for b in s["blocks"])]
    period = spec.get("period")
    if period and not (isinstance(period, dict) and isinstance(period.get("field"), str)
                       and isinstance(period.get("current"), list) and isinstance(period.get("previous") or [], list)):
        errors.append("period: needs 'field', and 'current' and 'previous' as lists.")
    filters = spec.get("filters") or []
    if not isinstance(filters, list) or not all(isinstance(f, dict) and isinstance(f.get("field"), str) for f in filters):
        errors.append("filters: must be a list, each with a 'field'.")
    if not isinstance(spec.get("controls") or {}, dict):
        errors.append("controls: must be a JSON object of metric and total.")
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        errors.append("The data must be a list of rows, each a JSON object.")
    return errors


def _column(name, columns, where):
    return [] if isinstance(name, str) and name in columns else [f"{where}: there is no column '{name}' in the data."]


def _check_metrics(spec, columns):
    errors = []
    for key, metric in spec["metrics"].items():
        where, kind = f"Metric '{key}'", metric.get("type")
        if not metric.get("label"):
            errors.append(f"{where}: add a label.")
        if metric.get("format") not in ("currency", "number", "percent"):
            errors.append(f"{where}: format '{metric.get('format')}' must be currency, number or percent.")
        if metric.get("good", "neutral") not in ("up", "down", "neutral"):
            errors.append(f"{where}: good '{metric['good']}' must be up, down or neutral.")
        if metric.get("currency") and metric["currency"] not in CURRENCIES:
            errors.append(f"{where}: '{metric['currency']}' is not a currency code.")
        if kind == "sum":
            errors += _column(metric.get("field"), columns, where)
        elif kind == "ratio":
            errors += _column(metric.get("num"), columns, where) + _column(metric.get("den"), columns, where)
        elif kind == "fixed":
            errors += [f"{where}: '{k}' must be a number." for k in ("value", "previous")
                       if metric.get(k) is not None and not _is_number(metric[k])]
        else:
            errors.append(f"{where}: type '{kind}' must be sum, ratio or fixed.")
        for name in metric.get("where") or {}:
            errors += _column(name, columns, where)
    return errors


def _check_period_and_filters(spec, rows, columns):
    errors = []
    period = spec.get("period")
    if period:
        errors += _column(period["field"], columns, "period")
        present = {str(r.get(period["field"])) for r in rows}
        if not period["current"]:
            errors.append("period: 'current' is empty.")
        errors += [f"period: '{v}' is not in the data." for v in period["current"] if str(v) not in present]
    for item in spec.get("filters") or []:
        errors += _column(item["field"], columns, "filters")
        if item.get("default") is not None and item["default"] not in [r.get(item["field"]) for r in rows]:
            errors.append(f"filters: default '{item['default']}' is not in the column '{item['field']}'.")
        if item.get("all") is False and item.get("default") is None:
            errors.append(f"filters: '{item['field']}' has no 'All' choice, so it needs a default.")
    return errors


def _check_block(spec, block, where, columns):
    kind = block.get("type")
    if kind not in BLOCKS:
        return [f"{where}: type '{kind}' must be one of {', '.join(BLOCKS)}."]
    errors = []
    if block.get("width", "half") not in ("full", "half"):
        errors.append(f"{where}: width '{block['width']}' must be full or half.")
    if kind != "kpis" and not block.get("title"):
        errors.append(f"{where}: add a title.")
    if kind == "custom":
        if not isinstance(block.get("option"), dict):
            errors.append(f"{where}: 'option' must be a JSON object.")
        elif _unsafe_option(block["option"]):
            errors.append(f"{where}: remove code, HTML and links from 'option'.")
        return errors
    names = block["metrics"] if "metrics" in block else [block.get("metric")]
    if not isinstance(names, list) or not names:
        return errors + [f"{where}: 'metrics' must be a list."]
    unknown = [n for n in names if not isinstance(n, str) or n not in spec["metrics"]]
    if unknown:
        return errors + [f"{where}: there is no metric '{n}'." for n in unknown]
    if kind == "kpis":
        return errors
    metrics = [spec["metrics"][n] for n in names]
    by = block.get("by")
    if kind == "table":
        if not isinstance(by, list) or not by:
            return errors + [f"{where}: 'by' must be a list of columns."]
        for name in by:
            errors += _column(name, columns, where)
    else:
        errors += _column(by, columns, where)
        if len({(m["format"], m.get("currency")) for m in metrics if "format" in m}) > 1:
            errors.append(f"{where}: metrics on one chart must share the same unit. Use two charts.")
    errors += [f"{where}: '{n}' is a fixed number, so it can only be a KPI." for n, m in zip(names, metrics)
               if m.get("type") == "fixed"]
    if block.get("split"):
        errors += _column(block["split"], columns, where)
    if kind in ("bar", "stacked") and len(names) != 1:
        errors.append(f"{where}: needs exactly one metric.")
    if block.get("split") and len(names) != 1:
        errors.append(f"{where}: 'split' works with one metric.")
    if kind == "stacked":
        if not block.get("split"):
            errors.append(f"{where}: add 'split', the column that divides each bar.")
        if metrics[0].get("type") != "sum":
            errors.append(f"{where}: '{names[0]}' is a ratio, and ratios cannot be stacked. Use a line or bar chart.")
    if kind == "compare" and len(names) == 1 and not (spec.get("period") or {}).get("previous"):
        errors.append(f"{where}: comparing one metric needs a previous period.")
    return errors


def _unsafe_option(value):
    if isinstance(value, dict):
        return any(str(k).lower() in LINK_KEYS and isinstance(v, str) or _unsafe_option(str(k)) or _unsafe_option(v)
                   for k, v in value.items())
    if isinstance(value, list):
        return any(_unsafe_option(v) for v in value)
    if isinstance(value, str):
        return bool(UNSAFE_OPTION.search(re.sub(r"[\x00-\x20\x7f\u00ad\u200b-\u200f\ufeff]", "", value).replace("\\", "/")))
    return False


def _check_numbers(spec, rows):
    fields = {m[k] for m in spec["metrics"].values() for k in ("field", "num", "den") if m.get(k)}
    errors = []
    for field in sorted(fields):
        for number, row in enumerate(rows, 1):
            if row.get(field) is not None and not _is_number(row[field]):
                errors.append(f"Row {number}: '{field}' is {row[field]!r}, not a number. Remove symbols and separators.")
                break
    return errors


def _check_currencies(spec, rows):
    field = spec.get("currency_field") or next((k for r in rows[:1] for k in r if k.lower() == "currency"), None)
    if not field:
        return []
    for item in spec.get("filters") or []:
        if item["field"] == field and item.get("all") is False:
            return []
    errors = []
    for metric in spec["metrics"].values():
        found = {str(r.get(field)) for r in matching(metric, rows)} if metric["type"] != "fixed" else set()
        if metric["format"] == "currency" and len(found) > 1:
            errors.append(f"'{metric['label']}' would add different currencies together ({', '.join(sorted(found))}). "
                          f"Make one metric per currency with 'where', or add a {field} filter with \"all\": false.")
    return errors


def _check_controls(spec, rows):
    errors = []
    period = spec.get("period")
    current = [r for r in rows if r.get(period["field"]) in period["current"]] if period else rows
    for key, expected in (spec.get("controls") or {}).items():
        if key not in spec["metrics"]:
            errors.append(f"controls: there is no metric '{key}'.")
        elif not _is_number(expected):
            errors.append(f"controls: '{key}' must be a number.")
        else:
            actual = total(spec["metrics"][key], current)
            if actual is None or not math.isclose(actual, expected, rel_tol=1e-4, abs_tol=1e-9):
                errors.append(f"{spec['metrics'][key]['label']} does not match the source: the dashboard has "
                              f"{'nothing' if actual is None else show(actual)}, the source has {show(expected)}. "
                              "Check the query, joins, dates and filters.")
    return errors


def _advice(spec, rows):
    advice = []
    for block in blocks(spec):
        count = len(block.get("metrics") or [])
        if block["type"] == "kpis" and count > 6:
            advice.append(f"{count} KPIs in one group is hard to scan. Consider splitting them into sections.")
        if block["type"] == "custom" and re.search(r"#[0-9a-f]{3,8}\b|rgba?\(", json.dumps(block["option"]), re.I):
            advice.append(f"'{block['title']}' sets its own colours. Remove them to use the company colours.")
    personal = sorted(f for f in used_fields(spec) if PERSONAL.search(f.replace("_", " ")) or PERSONAL.search(f))
    if personal:
        advice.append(f"These columns may hold personal details, and anyone with the file can read them: {', '.join(personal)}.")
    if len(rows) > 5000:
        advice.append(f"The data has {len(rows):,} rows. Summarise it in the query for a smaller, faster file.")
    controls = spec.get("controls") or {}
    unchecked = [m["label"] for k, m in spec["metrics"].items() if k not in controls and m["type"] != "fixed"]
    if unchecked:
        advice.append(f"Not checked against the source: {', '.join(unchecked)}. Add their totals to 'controls'.")
    missing = [m["label"] for m in spec["metrics"].values() if not m.get("definition")]
    if missing:
        advice.append(f"No definition given for: {', '.join(missing)}.")
    return advice
