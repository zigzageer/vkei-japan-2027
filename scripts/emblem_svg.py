#!/usr/bin/env python3
"""Swiss-Japanese Risograph concert poster SVG renderer mirroring src/emblems.js."""

import html
import re

DEFAULT_BG = "#1A1918"
DEFAULT_FG = "#F5F2EB"
DEFAULT_AC = "#B8292F"

FONT_SERIF = "'Hiragino Mincho ProN', 'Yu Mincho', 'MS PMincho', Georgia, serif"
FONT_SANS = "-apple-system, BlinkMacSystemFont, 'Helvetica Neue', Arial, sans-serif"

SHAPE_ALIAS = {
    "seal": "hanko",
    "crest": "diamond",
    "frame": "tanzaku",
}

SHAPE_KANJI = {
    "eclipse": "影",
    "rings": "響",
    "diamond": "華",
    "hanko": "祭",
    "slash": "黒",
    "crescent": "月",
    "ripple": "音",
    "grid": "夜",
    "sunburst": "光",
    "tanzaku": "紅",
}

SHAPE_STAGE = {
    "eclipse":  {"cx": 38, "cy": 52, "sx": 7,  "sy": 12, "sa": "start", "narrow": False},
    "rings":    {"cx": 52, "cy": 48, "sx": 89, "sy": 89, "sa": "end",   "narrow": False},
    "diamond":  {"cx": 48, "cy": 48, "sx": 89, "sy": 13, "sa": "end",   "narrow": True},
    "hanko":    {"cx": 48, "cy": 39, "sx": 78, "sy": 20, "sa": "end",   "narrow": False},
    "slash":    {"cx": 48, "cy": 48, "sx": 7,  "sy": 13, "sa": "start", "narrow": False},
    "crescent": {"cx": 46, "cy": 48, "sx": 7,  "sy": 12, "sa": "start", "narrow": False},
    "ripple":   {"cx": 52, "cy": 54, "sx": 6,  "sy": 12, "sa": "start", "narrow": False},
    "grid":     {"cx": 48, "cy": 48, "sx": 89, "sy": 14, "sa": "end",   "narrow": False},
    "sunburst": {"cx": 48, "cy": 46, "sx": 7,  "sy": 12, "sa": "start", "narrow": False},
    "tanzaku":  {"cx": 44, "cy": 48, "sx": 6,  "sy": 13, "sa": "start", "narrow": True},
}

_JP_OR_SYMBOL_RE = re.compile(r"[\u3000-\u30ff\u4e00-\u9fff\uff00-\uffef\u2200-\u22ff]")


def _esc_attr(val):
    return html.escape(str(val or ""), quote=True).replace("'", "&#39;")


def _has_japanese_or_symbol(text):
    return bool(_JP_OR_SYMBOL_RE.search(text))


def _normalize_shape(shape):
    s = str(shape or "eclipse").lower()
    s = SHAPE_ALIAS.get(s, s)
    return s if s in SHAPE_STAGE else "eclipse"


def _watermark_markup(shape, fg):
    f = _esc_attr(fg)
    kanji = SHAPE_KANJI.get(shape, "影")
    if shape == "eclipse":
        return f'<text x="90" y="88" text-anchor="end" font-size="84" font-weight="900" fill="{f}" fill-opacity="0.13" font-family="{FONT_SERIF}">{kanji}</text>'
    if shape == "rings":
        return f'<text x="10" y="84" text-anchor="start" font-size="82" font-weight="900" fill="{f}" fill-opacity="0.14" font-family="{FONT_SERIF}">{kanji}</text>'
    if shape == "diamond":
        return f'<text x="48" y="82" text-anchor="middle" font-size="84" font-weight="900" fill="{f}" fill-opacity="0.13" font-family="{FONT_SERIF}">{kanji}</text>'
    if shape == "hanko":
        return f'<text x="52" y="70" text-anchor="middle" font-size="84" font-weight="900" fill="{f}" fill-opacity="0.14" font-family="{FONT_SERIF}">{kanji}</text>'
    if shape == "slash":
        return f'<text x="8" y="78" text-anchor="start" font-size="86" font-weight="900" fill="{f}" fill-opacity="0.14" font-family="{FONT_SERIF}">{kanji}</text>'
    if shape == "crescent":
        return f'<text x="88" y="86" text-anchor="end" font-size="86" font-weight="900" fill="{f}" fill-opacity="0.14" font-family="{FONT_SERIF}">{kanji}</text>'
    if shape == "ripple":
        return f'<text x="6" y="90" text-anchor="start" font-size="84" font-weight="900" fill="{f}" fill-opacity="0.14" font-family="{FONT_SERIF}">{kanji}</text>'
    if shape == "grid":
        return f'<text x="88" y="84" text-anchor="end" font-size="84" font-weight="900" fill="{f}" fill-opacity="0.14" font-family="{FONT_SERIF}">{kanji}</text>'
    if shape == "sunburst":
        return f'<text x="88" y="88" text-anchor="end" font-size="84" font-weight="900" fill="{f}" fill-opacity="0.14" font-family="{FONT_SERIF}">{kanji}</text>'
    return f'<text x="44" y="84" text-anchor="middle" font-size="84" font-weight="900" fill="{f}" fill-opacity="0.14" font-family="{FONT_SERIF}">{kanji}</text>'


def _motif_markup(shape, bg, fg, ac):
    b = _esc_attr(bg)
    f = _esc_attr(fg)
    a = _esc_attr(ac)
    wm = _watermark_markup(shape, fg)

    if shape == "eclipse":
        return (
            f'<rect width="96" height="96" fill="{b}"/>'
            f'<rect x="44" y="0" width="52" height="54" fill="{a}"/>'
            f'<circle cx="56" cy="40" r="36" fill="{a}" fill-opacity="0.28" stroke="{a}" stroke-width="2.5"/>'
            f"{wm}"
            f'<circle cx="38" cy="52" r="29" fill="{b}" stroke="{f}" stroke-width="1" stroke-opacity="0.45"/>'
            f'<line x1="0" y1="16" x2="96" y2="16" stroke="{f}" stroke-width="0.9" stroke-opacity="0.35"/>'
            f'<line x1="44" y1="0" x2="44" y2="54" stroke="{b}" stroke-width="1.5"/>'
            f'<circle cx="78" cy="10" r="2.2" fill="{b}"/>'
        )
    if shape == "rings":
        return (
            f'<rect width="96" height="96" fill="{b}"/>'
            f'<rect x="0" y="0" width="30" height="96" fill="{a}"/>'
            f"{wm}"
            f'<circle cx="52" cy="48" r="42" fill="none" stroke="{f}" stroke-width="0.9" stroke-opacity="0.35"/>'
            f'<circle cx="52" cy="48" r="32" fill="none" stroke="{a}" stroke-width="3.5"/>'
            f'<circle cx="52" cy="48" r="24" fill="{b}" stroke="{f}" stroke-width="1" stroke-opacity="0.55"/>'
            f'<line x1="0" y1="48" x2="28" y2="48" stroke="{b}" stroke-width="1.5"/>'
            f'<line x1="76" y1="48" x2="96" y2="48" stroke="{f}" stroke-width="0.9" stroke-opacity="0.35"/>'
            f'<line x1="52" y1="0" x2="52" y2="16" stroke="{a}" stroke-width="1.5"/>'
        )
    if shape == "diamond":
        return (
            f'<rect width="96" height="96" fill="{b}"/>'
            f'<polygon points="0,0 44,0 0,44" fill="{a}"/>'
            f'<polygon points="96,52 96,96 52,96" fill="{a}"/>'
            f"{wm}"
            f'<polygon points="48,10 86,48 48,86 10,48" fill="none" stroke="{a}" stroke-width="2.5"/>'
            f'<polygon points="48,18 78,48 48,78 18,48" fill="{b}" stroke="{f}" stroke-width="0.95" stroke-opacity="0.5"/>'
            f'<path d="M48 0v10M48 86v10M0 48h10M86 48h10" stroke="{a}" stroke-width="1.5"/>'
            f'<line x1="0" y1="18" x2="96" y2="18" stroke="{f}" stroke-width="0.8" stroke-opacity="0.28"/>'
        )
    if shape == "hanko":
        return (
            f'<rect width="96" height="96" fill="{b}"/>'
            f'<rect x="0" y="70" width="96" height="26" fill="{a}"/>'
            f"{wm}"
            f'<path d="M10 6h76l4 4v56H6V10z" fill="{b}" stroke="{a}" stroke-width="3.75"/>'
            f'<rect x="15" y="11" width="66" height="49" fill="none" stroke="{f}" stroke-width="0.9" stroke-opacity="0.45"/>'
            f'<path d="M4 24h6M86 24h6M4 44h6M86 44h6" stroke="{b}" stroke-width="2.5"/>'
            f'<rect x="10" y="81" width="24" height="3" fill="{b}"/>'
        )
    if shape == "slash":
        return (
            f'<rect width="96" height="96" fill="{b}"/>'
            f'<polygon points="34,0 96,0 96,62" fill="{a}"/>'
            f'<polygon points="0,58 0,96 38,96" fill="{a}"/>'
            f"{wm}"
            f'<line x1="0" y1="50" x2="50" y2="0" stroke="{f}" stroke-width="1.2" stroke-opacity="0.5"/>'
            f'<line x1="46" y1="96" x2="96" y2="46" stroke="{f}" stroke-width="1.2" stroke-opacity="0.5"/>'
            f'<line x1="0" y1="78" x2="96" y2="78" stroke="{f}" stroke-width="0.85" stroke-opacity="0.3"/>'
            f'<circle cx="80" cy="16" r="2.2" fill="{b}"/>'
        )
    if shape == "crescent":
        return (
            f'<rect width="96" height="96" fill="{b}"/>'
            f'<rect x="56" y="0" width="40" height="96" fill="{a}"/>'
            f"{wm}"
            f'<path d="M46 10A38 38 0 0 0 46 86A26 38 0 0 1 46 10z" fill="{a}"/>'
            f'<path d="M56 14A34 34 0 0 1 56 82A22 34 0 0 0 56 14z" fill="{b}"/>'
            f'<circle cx="46" cy="48" r="22" fill="{b}" stroke="{f}" stroke-width="0.9" stroke-opacity="0.45"/>'
            f'<line x1="0" y1="16" x2="56" y2="16" stroke="{f}" stroke-width="0.85" stroke-opacity="0.32"/>'
            f'<line x1="56" y1="16" x2="96" y2="16" stroke="{b}" stroke-width="1.5"/>'
        )
    if shape == "ripple":
        return (
            f'<rect width="96" height="96" fill="{b}"/>'
            f'<rect x="0" y="0" width="96" height="18" fill="{a}"/>'
            f'<rect x="0" y="0" width="26" height="18" fill="{b}"/>'
            f"{wm}"
            f'<circle cx="52" cy="54" r="48" fill="none" stroke="{f}" stroke-width="0.85" stroke-opacity="0.26"/>'
            f'<circle cx="52" cy="54" r="39" fill="none" stroke="{a}" stroke-width="2.2"/>'
            f'<circle cx="52" cy="54" r="30" fill="none" stroke="{f}" stroke-width="1" stroke-opacity="0.45"/>'
            f'<circle cx="52" cy="54" r="22" fill="{b}" stroke="{a}" stroke-width="1.6"/>'
            f'<line x1="0" y1="18" x2="96" y2="18" stroke="{f}" stroke-width="0.9" stroke-opacity="0.4"/>'
            f'<line x1="0" y1="54" x2="30" y2="54" stroke="{f}" stroke-width="0.85" stroke-opacity="0.32"/>'
        )
    if shape == "grid":
        return (
            f'<rect width="96" height="96" fill="{b}"/>'
            f'<rect x="0" y="0" width="22" height="22" fill="{a}"/>'
            f'<rect x="74" y="22" width="22" height="26" fill="{a}"/>'
            f'<rect x="74" y="74" width="22" height="22" fill="{a}"/>'
            f"{wm}"
            f'<line x1="22" y1="0" x2="22" y2="96" stroke="{f}" stroke-width="1" stroke-opacity="0.42"/>'
            f'<line x1="74" y1="0" x2="74" y2="96" stroke="{f}" stroke-width="1" stroke-opacity="0.42"/>'
            f'<line x1="0" y1="22" x2="96" y2="22" stroke="{f}" stroke-width="1" stroke-opacity="0.42"/>'
            f'<line x1="0" y1="74" x2="96" y2="74" stroke="{f}" stroke-width="1" stroke-opacity="0.42"/>'
            f'<line x1="0" y1="48" x2="22" y2="48" stroke="{f}" stroke-width="0.9" stroke-opacity="0.35"/>'
            f'<line x1="48" y1="74" x2="48" y2="96" stroke="{f}" stroke-width="0.9" stroke-opacity="0.35"/>'
        )
    if shape == "sunburst":
        return (
            f'<rect width="96" height="96" fill="{b}"/>'
            f'<rect x="0" y="76" width="38" height="20" fill="{a}"/>'
            f"{wm}"
            f'<g stroke="{a}" stroke-width="2.4" stroke-linecap="butt">'
            '<line x1="48" y1="46" x2="106" y2="46"/>'
            '<line x1="48" y1="46" x2="98" y2="75"/>'
            '<line x1="48" y1="46" x2="77" y2="96"/>'
            '<line x1="48" y1="46" x2="48" y2="104"/>'
            '<line x1="48" y1="46" x2="19" y2="96"/>'
            '<line x1="48" y1="46" x2="-2" y2="75"/>'
            '<line x1="48" y1="46" x2="-10" y2="46"/>'
            '<line x1="48" y1="46" x2="-2" y2="17"/>'
            '<line x1="48" y1="46" x2="19" y2="-4"/>'
            '<line x1="48" y1="46" x2="48" y2="-12"/>'
            '<line x1="48" y1="46" x2="77" y2="-4"/>'
            '<line x1="48" y1="46" x2="98" y2="17"/>'
            "</g>"
            f'<circle cx="48" cy="46" r="23" fill="{b}" stroke="{f}" stroke-width="1" stroke-opacity="0.55"/>'
            f'<line x1="0" y1="76" x2="96" y2="76" stroke="{f}" stroke-width="0.9" stroke-opacity="0.4"/>'
            f'<line x1="0" y1="16" x2="96" y2="16" stroke="{f}" stroke-width="0.8" stroke-opacity="0.25"/>'
            f'<circle cx="48" cy="27" r="2.2" fill="{a}"/>'
        )
    return (
        f'<rect width="96" height="96" fill="{b}"/>'
        f'<rect x="76" y="0" width="20" height="96" fill="{a}"/>'
        f"{wm}"
        f'<rect x="20" y="6" width="48" height="84" fill="{b}" stroke="{a}" stroke-width="2.2"/>'
        f'<line x1="25" y1="18" x2="63" y2="18" stroke="{f}" stroke-width="1" stroke-opacity="0.5"/>'
        f'<line x1="25" y1="78" x2="63" y2="78" stroke="{f}" stroke-width="1" stroke-opacity="0.5"/>'
        f'<line x1="72" y1="6" x2="72" y2="90" stroke="{f}" stroke-width="0.85" stroke-opacity="0.32"/>'
        f'<line x1="76" y1="18" x2="96" y2="18" stroke="{b}" stroke-width="1.5"/>'
        f'<line x1="76" y1="78" x2="96" y2="78" stroke="{b}" stroke-width="1.5"/>'
        f'<circle cx="44" cy="11.5" r="2" fill="{a}"/>'
    )


def render_crest_svg(art, size=56):
    data = art or {}
    try:
        px = int(size) or 56
    except (TypeError, ValueError):
        px = 56
    shape = _normalize_shape(data.get("shape"))
    stage = SHAPE_STAGE[shape]
    bg = data.get("bg") or DEFAULT_BG
    fg = data.get("fg") or DEFAULT_FG
    ac = data.get("accent") or DEFAULT_AC
    label = str(data.get("mono") or data.get("abbr") or "音")
    is_jp = _has_japanese_or_symbol(label)
    length = len(label)
    fs = 36 if length <= 1 else (27 if length == 2 else 20)
    if stage["narrow"] and length >= 2:
        fs = 23 if length == 2 else 18
    ty = stage["cy"] + int(fs * 0.35 + 0.5)
    font_family = FONT_SERIF if is_jp else FONT_SANS
    ls = ' letter-spacing="0.04em"' if (not is_jp and length >= 2) else ""
    f_esc = _esc_attr(fg)

    return (
        f'<svg class="artist-crest" xmlns="http://www.w3.org/2000/svg" width="{px}" height="{px}" '
        f'viewBox="0 0 96 96" overflow="hidden" aria-hidden="true" focusable="false">'
        f"{_motif_markup(shape, bg, fg, ac)}"
        f'<text x="{stage["sx"]}" y="{stage["sy"]}" text-anchor="{stage["sa"]}" '
        f'font-size="7.5" font-weight="700" letter-spacing="0.08em" fill="{f_esc}" '
        f'fill-opacity="0.74" font-family="{FONT_SANS}">&#39;27</text>'
        f'<text x="{stage["cx"]}" y="{ty}" text-anchor="middle" font-size="{fs}" font-weight="700"{ls} '
        f'fill="{f_esc}" font-family="{font_family}">{_esc_attr(label)}</text></svg>'
    )


def brand_seal_svg():
    return (
        '<svg class="brand-hanko" xmlns="http://www.w3.org/2000/svg" width="22" height="22" '
        'viewBox="0 0 22 22" aria-hidden="true" focusable="false">'
        '<path d="M2.5 1h17L21 2.5v17L19.5 21h-17L1 19.5v-17z" fill="#C41E28"/>'
        '<rect x="10.1" y="3.5" width="1.8" height="2" fill="#FBF9F5"/>'
        '<rect x="5.2" y="6.3" width="11.6" height="1.6" fill="#FBF9F5"/>'
        '<rect x="7.3" y="8.3" width="1.6" height="2" fill="#FBF9F5"/>'
        '<rect x="13.1" y="8.3" width="1.6" height="2" fill="#FBF9F5"/>'
        '<rect x="4" y="10.7" width="14" height="1.6" fill="#FBF9F5"/>'
        '<rect x="6.6" y="13.4" width="8.8" height="4.8" fill="none" stroke="#FBF9F5" stroke-width="1.45"/>'
        '<rect x="7" y="15.2" width="8" height="1.15" fill="#FBF9F5"/>'
        "</svg>"
    )
