import pytest
from colors import contrast, difference, palette

ACCENTS = ["#FFE600", "#0B5FFF", "#101010", "#FFFFFF", "#C0262D", "#0A7D4F", "#7a7a7a"]
KEYS = {"page", "card", "line", "grid", "text", "muted", "accent", "on_accent", "series", "good", "bad", "warn"}


def test_contrast_black_on_white():
    assert contrast("#000000", "#FFFFFF") == pytest.approx(21, abs=0.01)


@pytest.mark.parametrize("mode", ["light", "dark"])
@pytest.mark.parametrize("accent", ACCENTS)
def test_text_is_readable_for_any_brand_colour(accent, mode):
    p = palette(accent, None)[mode]
    assert set(p) == KEYS
    for key in ("text", "muted", "good", "bad", "warn"):
        assert contrast(p[key], p["card"]) >= 4.5, key
        assert contrast(p[key], p["page"]) >= 4.5, key
    assert contrast(p["on_accent"], p["accent"]) >= 4.5
    assert contrast(p["accent"], p["card"]) >= 3


@pytest.mark.parametrize("mode", ["light", "dark"])
@pytest.mark.parametrize("accent", ACCENTS)
def test_series_has_six_visible_different_colours_starting_with_the_brand(accent, mode):
    p = palette(accent, None)[mode]
    assert p["series"][0] == p["accent"]
    assert len(set(p["series"])) == 6
    assert all(contrast(c, p["card"]) >= 2 for c in p["series"])


def test_readable_brand_colour_is_kept_exactly():
    assert palette("#0B5FFF", None)["light"]["accent"] == "#0b5fff"


def test_second_brand_colour_is_the_second_series():
    assert palette("#0B5FFF", "#C2410C")["light"]["series"][1] == "#c2410c"


@pytest.mark.parametrize("bad", ["blue", "#12", None, "#GGGGGG"])
def test_invalid_colour_is_named(bad):
    with pytest.raises(ValueError, match=str(bad)):
        palette(bad, None)


@pytest.mark.parametrize("mode", ["light", "dark"])
@pytest.mark.parametrize("accent", ACCENTS + ["#7C3AED", "#F47230", "#00A888"])
def test_neighbouring_series_are_distinct_including_for_colour_blind_readers(accent, mode):
    series = palette(accent, None)[mode]["series"]
    for a, b in zip(series, series[1:]):
        normal, colour_blind = difference(a, b)
        assert normal >= 15, (a, b)
        assert colour_blind >= 6, (a, b)
