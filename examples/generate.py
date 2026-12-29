"""Create the sample data, settings and finished dashboards. Every number is made up.

    python examples/generate.py
"""
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "skill" / "brand-dashboards" / "scripts"))

from build import build  # noqa: E402
from check import check_brand, check_spec, total  # noqa: E402

MONTHS = [f"{y}-{m:02}" for y in (2025, 2026) for m in range(1, 13)][:23]
YEAR = {"field": "month", "current": MONTHS[12:], "previous": MONTHS[:11],
        "current_label": "Jan – Nov 2026", "previous_label": "Jan – Nov 2025"}


def sales(rng):
    regions = {"North": 1.0, "South": 0.8, "East": 0.65, "West": 0.9, "Online": 1.3}
    products = {"Bakery": 1.0, "Dairy": 1.4, "Frozen": 0.8, "Pantry": 1.1}
    rows = []
    for i, month in enumerate(MONTHS):
        for region, r in regions.items():
            for product, p in products.items():
                growth = 1 + i * (0.018 if region == "Online" else 0.004)
                revenue = round(42000 * r * p * growth * rng.uniform(0.9, 1.1))
                rows.append({"month": month, "region": region, "product": product, "revenue": revenue,
                             "profit": round(revenue * rng.uniform(0.22, 0.34)), "plan": round(42000 * r * p * 1.09),
                             "orders": round(revenue / rng.uniform(58, 66))})
    spec = {
        "title": "Sales performance", "subtitle": "Revenue, margin and orders for all regions. December is not in yet.",
        "as_of": "2026-11-30", "source": "Made-up sales data", "sample_data": True, "period": YEAR,
        "filters": [{"field": "region", "label": "Region"}, {"field": "product", "label": "Product"}],
        "metrics": {
            "revenue": {"label": "Revenue", "type": "sum", "field": "revenue", "format": "currency", "good": "up", "definition": "Invoiced sales, excluding tax"},
            "profit": {"label": "Gross profit", "type": "sum", "field": "profit", "format": "currency", "good": "up", "definition": "Revenue less cost of goods"},
            "margin": {"label": "Gross margin", "type": "ratio", "num": "profit", "den": "revenue", "format": "percent", "good": "up", "definition": "Gross profit / revenue"},
            "aov": {"label": "Average order", "type": "ratio", "num": "revenue", "den": "orders", "format": "currency", "good": "up", "definition": "Revenue / orders"},
            "plan": {"label": "Plan", "type": "sum", "field": "plan", "format": "currency", "definition": "Approved 2026 budget"}},
        "sections": [
            {"heading": "Are we growing?", "blocks": [
                {"type": "kpis", "metrics": ["revenue", "profit", "margin", "aov"]},
                {"type": "compare", "title": "Revenue by month, this year and last", "metric": "revenue", "by": "month", "width": "full"}]},
            {"heading": "Where does it come from?", "blocks": [
                {"type": "bar", "title": "Revenue by region", "metric": "revenue", "by": "region"},
                {"type": "compare", "title": "Revenue and plan by product", "metrics": ["revenue", "plan"], "by": "product"},
                {"type": "stacked", "title": "Product mix by month", "metric": "revenue", "by": "month", "split": "product"},
                {"type": "line", "title": "Gross margin by month", "metric": "margin", "by": "month"},
                {"type": "table", "title": "Region and product detail", "by": ["region", "product"], "metrics": ["revenue", "profit", "margin"], "change": True}]}]}
    return spec, rows


def subscriptions(rng):
    plans = {"Starter": (29, 900), "Team": (99, 420), "Business": (349, 95)}
    rows = []
    for i, month in enumerate(MONTHS):
        for plan, (price, base) in plans.items():
            start = round(base * (1 + 0.03 * i))
            lost = round(start * rng.uniform(0.015, 0.045))
            rows.append({"month": month, "plan": plan, "subscribers": start, "lost": lost,
                         "joined": lost + round(start * 0.03), "mrr": start * price})
    spec = {
        "title": "Subscriptions", "subtitle": "Recurring revenue and churn in November 2026, against October.",
        "as_of": "2026-11-30", "source": "Snowflake FINANCE.SUBSCRIPTIONS", "sample_data": True,
        "period": {"field": "month", "current": ["2026-11"], "previous": ["2026-10"]},
        "filters": [{"field": "plan", "label": "Plan"}],
        "metrics": {
            "mrr": {"label": "Monthly recurring revenue", "type": "sum", "field": "mrr", "format": "currency", "currency": "EUR", "good": "up", "definition": "Active subscribers x plan price"},
            "subs": {"label": "Subscribers", "type": "sum", "field": "subscribers", "format": "number", "good": "up", "definition": "Active at the start of the month"},
            "churn": {"label": "Churn", "type": "ratio", "num": "lost", "den": "subscribers", "format": "percent", "good": "down", "definition": "Cancelled in the month / subscribers at the start"},
            "joined": {"label": "New subscribers", "type": "sum", "field": "joined", "format": "number", "good": "up", "definition": "First payment in the month"},
            "arpu": {"label": "Revenue per subscriber", "type": "ratio", "num": "mrr", "den": "subscribers", "format": "currency", "currency": "EUR", "good": "up", "definition": "Recurring revenue / subscribers"},
            "nps": {"label": "Customer score", "type": "fixed", "value": 46, "previous": 43, "format": "number", "good": "up", "definition": "Net promoter score from the monthly survey"}},
        "sections": [{"blocks": [
            {"type": "kpis", "metrics": ["mrr", "subs", "churn", "joined", "arpu", "nps"]},
            {"type": "line", "title": "Recurring revenue by plan", "metric": "mrr", "by": "month", "split": "plan", "width": "full"},
            {"type": "line", "title": "Churn by month", "metric": "churn", "by": "month"},
            {"type": "bar", "title": "Subscribers by plan", "metric": "subs", "by": "plan"},
            {"type": "table", "title": "Plan detail", "by": ["plan"], "metrics": ["mrr", "subs", "churn", "joined"]}]}]}
    return spec, rows


def operations(rng):
    hubs = ["Chennai", "Mumbai", "Delhi", "Bengaluru", "Kolkata", "Pune", "Hyderabad", "Kochi"]
    rows = []
    for i, month in enumerate(MONTHS):
        for h, hub in enumerate(hubs):
            for service in ("Express", "Standard"):
                count = round((5200 - h * 480) * (0.45 if service == "Express" else 1) * (1 + i * 0.01) * rng.uniform(0.92, 1.08))
                rows.append({"month": month, "hub": hub, "service": service, "deliveries": count,
                             "late": round(count * rng.uniform(0.03, 0.09)), "cost": round(count * rng.uniform(88, 121))})
    spec = {
        "title": "Delivery operations", "subtitle": "Volume, lateness and cost for all hubs, January to November 2026.",
        "as_of": "2026-11-30", "source": "deliveries.csv", "sample_data": True, "period": YEAR,
        "filters": [{"field": "hub", "label": "Hub"}, {"field": "service", "label": "Service"}],
        "metrics": {
            "deliveries": {"label": "Deliveries", "type": "sum", "field": "deliveries", "format": "number", "good": "up", "definition": "Parcels delivered"},
            "late": {"label": "Late deliveries", "type": "ratio", "num": "late", "den": "deliveries", "format": "percent", "good": "down", "definition": "Delivered after the promised time / all deliveries"},
            "cost": {"label": "Delivery cost", "type": "sum", "field": "cost", "format": "currency", "currency": "INR", "good": "down", "definition": "Fuel, drivers and vehicles"},
            "unit": {"label": "Cost per delivery", "type": "ratio", "num": "cost", "den": "deliveries", "format": "currency", "currency": "INR", "good": "down", "definition": "Delivery cost / deliveries"}},
        "sections": [{"blocks": [
            {"type": "kpis", "metrics": ["deliveries", "late", "cost", "unit"]},
            {"type": "line", "title": "Late deliveries by month", "metric": "late", "by": "month", "width": "full"},
            {"type": "bar", "title": "Deliveries by hub", "metric": "deliveries", "by": "hub"},
            {"type": "bar", "title": "Late deliveries by hub", "metric": "late", "by": "hub"},
            {"type": "table", "title": "Hub detail", "by": ["hub", "service"], "metrics": ["deliveries", "late", "cost", "unit"]}]}]}
    return spec, rows


SETS = {"sales": sales, "subscriptions": subscriptions, "operations": operations}
BRANDS = ("harbour-foods", "volt-logistics")


def main():
    for folder in ("data", "dashboards"):
        (HERE / folder).mkdir(exist_ok=True)
    for name, make in SETS.items():
        spec, rows = make(random.Random(2026))
        current = [r for r in rows if r["month"] in spec["period"]["current"]]
        spec["controls"] = {k: total(m, current) for k, m in spec["metrics"].items() if m["type"] != "fixed"}
        before = [r for r in rows if r["month"] in spec["period"]["previous"]]
        spec["controls_previous"] = {k: total(m, before) for k, m in spec["metrics"].items() if m["type"] != "fixed"}
        errors, advice = check_spec(spec, rows)
        assert not errors and not advice, (errors, advice)
        (HERE / "data" / f"{name}.spec.json").write_text(json.dumps(spec, indent=2, ensure_ascii=False), encoding="utf-8")
        (HERE / "data" / f"{name}.data.json").write_text("[\n" + ",\n".join(json.dumps(r) for r in rows) + "\n]", encoding="utf-8")
        if name == "sales":  # The sample a company sees during setup.
            sample = HERE.parent / "skill" / "brand-dashboards" / "template" / "sample.json"
            sample.write_text(json.dumps({"spec": spec, "rows": rows}, separators=(",", ":")), encoding="utf-8")
        for slug in BRANDS:
            folder = HERE / "brands" / slug
            brand = json.loads((folder / "brand.json").read_text(encoding="utf-8"))
            assert not check_brand(brand, folder)
            (HERE / "dashboards" / f"{name}-{slug}.html").write_text(build(spec, rows, brand, folder), encoding="utf-8")


if __name__ == "__main__":
    main()
