import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skill" / "brand-dashboards"
sys.path.insert(0, str(SKILL / "scripts"))

import copy
import json

import pytest

BRAND = json.loads('{"company": "Acme", "logo": null, "accent": "#0B5FFF", "accent2": null,'
                   '"font": {"family": "system-ui", "file": null}, "locale": "en-US", "currency": "USD", "theme": "auto"}')
SPEC = {
    "title": "Sales", "subtitle": "Revenue by region", "as_of": "2026-11-30", "source": "BigQuery sales.orders",
    "period": {"field": "month", "current": ["2026-11"], "previous": ["2026-10"]},
    "filters": [{"field": "region", "label": "Region"}],
    "metrics": {
        "revenue": {"label": "Revenue", "type": "sum", "field": "revenue", "format": "currency", "good": "up",
                    "definition": "Invoiced sales"},
        "margin": {"label": "Margin", "type": "ratio", "num": "profit", "den": "revenue", "format": "percent",
                   "good": "up", "definition": "Profit / revenue"}},
    "sections": [{"heading": "Overview", "blocks": [
        {"type": "kpis", "metrics": ["revenue", "margin"]},
        {"type": "line", "title": "Revenue by month", "metric": "revenue", "by": "month"},
        {"type": "table", "title": "Detail", "by": ["region"], "metrics": ["revenue", "margin"]}]}],
    "controls": {"revenue": 99, "margin": 40 / 99}}
ROWS = [
    {"month": "2026-10", "region": "North", "revenue": 50, "profit": 20},
    {"month": "2026-10", "region": "South", "revenue": 40, "profit": 10},
    {"month": "2026-11", "region": "North", "revenue": 60, "profit": 30},
    {"month": "2026-11", "region": "South", "revenue": 39, "profit": 10}]


@pytest.fixture
def brand():
    return copy.deepcopy(BRAND)


@pytest.fixture
def spec():
    return copy.deepcopy(SPEC)


@pytest.fixture
def rows():
    return copy.deepcopy(ROWS)
