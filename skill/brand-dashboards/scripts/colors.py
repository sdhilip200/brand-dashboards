"""Work out a full, readable light and dark palette from one or two brand colours."""
import colorsys
import itertools
import re

HEX = re.compile(r"#[0-9a-fA-F]{6}")

SURFACES = {
    "light": {"page": "#f6f7f9", "card": "#ffffff", "line": "#dfe2e7", "grid": "#eceef1",
              "text": "#16181d", "muted": "#5b616e", "good": "#17703a", "bad": "#b42318", "warn": "#8a5a00"},
    "dark": {"page": "#0f1115", "card": "#191c22", "line": "#2d323c", "grid": "#262a33",
             "text": "#f0f2f5", "muted": "#a4abb8", "good": "#53c578", "bad": "#ff8078", "warn": "#e5b23c"},
}
# Default chart colours in an order that keeps neighbours distinct for colour-blind readers.
SERIES = {
    "light": ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"],
    "dark": ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"],
}


def _rgb(value):
    if not isinstance(value, str) or not HEX.fullmatch(value):
        raise ValueError(f"'{value}' is not a colour code. Use six digits, like #0B5FFF.")
    return tuple(int(value[i:i + 2], 16) / 255 for i in (1, 3, 5))


def _linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _luminance(value):
    r, g, b = (_linear(c) for c in _rgb(value))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    """WCAG contrast ratio, from 1 to 21."""
    hi, lo = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


# Simulated red-blind and green-blind vision (Machado et al., 2009), applied to linear RGB.
COLOUR_BLIND = (
    ((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216), (-0.003882, -0.048116, 1.051998)),
    ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413), (-0.011820, 0.042940, 0.968881)),
)


def _oklab(r, g, b):
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def difference(a, b):
    """How different two colours look: (normal vision, worst colour-blind case). OKLab distance x 100."""
    def views(value):
        rgb = [_linear(c) for c in _rgb(value)]
        yield _oklab(*rgb)
        for matrix in COLOUR_BLIND:
            yield _oklab(*(min(max(sum(m * c for m, c in zip(row, rgb)), 0), 1) for row in matrix))
    normal, *blind = (100 * sum((x - y) ** 2 for x, y in zip(p, q)) ** 0.5 for p, q in zip(views(a), views(b)))
    return normal, min(blind)


def _series(brand, candidates):
    """Brand colours first, then the order of default colours whose neighbours are easiest to tell apart."""
    colours = brand + [c for c in candidates if c not in brand]
    pairs = {(a, b): difference(a, b) for a in colours for b in colours if a != b}

    def score(rest):
        order = brand[-1:] + list(rest)
        neighbours = min(min(pairs[p][0] / 15, pairs[p][1] / 8, 1.3) for p in zip(order, order[1:]))
        anywhere = min(pairs[p][0] / 10 for p in itertools.combinations(brand + list(rest), 2))
        return min(neighbours, anywhere)

    options = itertools.permutations(colours[len(brand):], 6 - len(brand))
    return brand + list(max(options, key=score))


def _readable(value, surface, minimum, darker):
    """Keep the hue; move lightness only as far as needed to reach the contrast."""
    h, l, s = colorsys.rgb_to_hls(*_rgb(value))
    result = value.lower()
    while contrast(result, surface) < minimum and 0 <= l <= 1:
        l += -0.01 if darker else 0.01
        rgb = colorsys.hls_to_rgb(h, min(max(l, 0), 1), s)
        result = "#" + "".join(f"{round(c * 255):02x}" for c in rgb)
    return result


def palette(accent, accent2):
    """Return {"light": {...}, "dark": {...}} with every colour the template uses."""
    result = {}
    for mode, surface in SURFACES.items():
        darker = mode == "light"
        main = _readable(accent, surface["card"], 3, darker) if _rgb(accent) else None
        chosen = [main]
        if accent2:
            second = _readable(accent2, surface["card"], 3, darker) if _rgb(accent2) else None
            normal, colour_blind = difference(main, second)
            if normal >= 15 and colour_blind >= 6:  # Too alike to tell apart on a chart otherwise.
                chosen.append(second)
        on = next(c for c in ("#ffffff", "#0b0b0b", "#000000") if contrast(c, main) >= 4.5)
        result[mode] = {**surface, "accent": main, "on_accent": on, "series": _series(chosen, SERIES[mode])}
    return result
