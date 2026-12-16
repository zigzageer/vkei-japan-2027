#!/usr/bin/env python3
"""Swiss-Japanese geometric kamon/emblem SVG renderer mirroring src/emblems.js."""

import html
import re

DEFAULT_BG = "#1A1918"
DEFAULT_FG = "#F5F2EB"
DEFAULT_AC = "#B8292F"

SHAPE_ALIAS = {
    "seal": "hanko",
    "crest": "diamond",
    "frame": "tanzaku",
}

_JP_OR_SYMBOL_RE = re.compile(r"[\u3000-\u30ff\u4e00-\u9fff\uff00-\uffef\u2200-\u22ff]")


def _esc_attr(val):
    return html.escape(str(val or ""), quote=True).replace("'", "&#39;")


def _has_japanese_or_symbol(text):
    return bool(_JP_OR_SYMBOL_RE.search(text))


def _normalize_shape(shape):
    s = str(shape or "eclipse").lower()
    return SHAPE_ALIAS.get(s, s)


def _motif_markup(shape, bg, fg, ac):
    b = _esc_attr(bg)
    f = _esc_attr(fg)
    a = _esc_attr(ac)

    if shape == "eclipse":
        return (
            f'<rect width="64" height="64" fill="{b}"/>'
            f'<circle cx="34" cy="30" r="21" fill="{a}" fill-opacity="0.18" stroke="{a}" stroke-width="2"/>'
            f'<circle cx="29" cy="34" r="18" fill="{b}" stroke="{f}" stroke-width="0.75" stroke-opacity="0.32"/>'
            f'<circle cx="50" cy="14" r="1.8" fill="{a}"/>'
        )
    if shape == "rings":
        return (
            f'<rect width="64" height="64" fill="{b}"/>'
            f'<circle cx="32" cy="32" r="26" fill="none" stroke="{a}" stroke-width="0.75" stroke-opacity="0.5"/>'
            f'<circle cx="24" cy="32" r="16" fill="none" stroke="{a}" stroke-width="1.75"/>'
            f'<circle cx="40" cy="32" r="16" fill="none" stroke="{f}" stroke-width="1.2" stroke-opacity="0.48"/>'
            f'<circle cx="32" cy="32" r="12.5" fill="{b}"/>'
        )
    if shape == "diamond":
        return (
            f'<rect width="64" height="64" fill="{b}"/>'
            f'<rect x="4" y="4" width="56" height="56" fill="none" stroke="{f}" stroke-width="0.75" stroke-opacity="0.22"/>'
            f'<polygon points="32,5 59,32 32,59 5,32" fill="none" stroke="{a}" stroke-width="2"/>'
            f'<polygon points="32,12 52,32 32,52 12,32" fill="{b}" stroke="{f}" stroke-width="0.9" stroke-opacity="0.45"/>'
            f'<path d="M32 2v7M32 55v7M2 32h7M55 32h7" stroke="{a}" stroke-width="1.5"/>'
        )
    if shape == "hanko":
        return (
            f'<rect width="64" height="64" fill="{b}"/>'
            f'<path d="M10 6h44l4 4v44l-4 4H10l-4-4V10z" fill="none" stroke="{a}" stroke-width="2.75"/>'
            f'<path d="M13 10h38l3 3v38l-3 3H13l-3-3V13z" fill="none" stroke="{f}" stroke-width="0.85" stroke-opacity="0.45"/>'
            f'<path d="M5 17h5M54 17h5M5 47h5M54 47h5" stroke="{b}" stroke-width="1.75"/>'
        )
    if shape == "slash":
        return (
            f'<rect width="64" height="64" fill="{b}"/>'
            f'<polygon points="38,0 64,0 64,26" fill="{a}"/>'
            f'<polygon points="0,40 0,64 24,64" fill="{a}"/>'
            f'<line x1="0" y1="36" x2="36" y2="0" stroke="{f}" stroke-width="1" stroke-opacity="0.35"/>'
            f'<line x1="28" y1="64" x2="64" y2="28" stroke="{f}" stroke-width="1" stroke-opacity="0.35"/>'
        )
    if shape == "crescent":
        return (
            f'<rect width="64" height="64" fill="{b}"/>'
            f'<circle cx="32" cy="32" r="26" fill="none" stroke="{f}" stroke-width="0.65" stroke-opacity="0.25"/>'
            f'<path d="M24 10A22 22 0 0 0 24 54A14 22 0 0 1 24 10z" fill="{a}"/>'
            f'<path d="M40 10A22 22 0 0 1 40 54A14 22 0 0 0 40 10z" fill="{f}" fill-opacity="0.32"/>'
        )
    if shape == "ripple":
        return (
            f'<rect width="64" height="64" fill="{b}"/>'
            f'<circle cx="32" cy="32" r="28" fill="none" stroke="{f}" stroke-width="0.75" stroke-opacity="0.24"/>'
            f'<circle cx="32" cy="32" r="23" fill="none" stroke="{a}" stroke-width="1.4" stroke-opacity="0.85"/>'
            f'<circle cx="32" cy="32" r="18" fill="none" stroke="{f}" stroke-width="0.9" stroke-opacity="0.45"/>'
            f'<circle cx="32" cy="32" r="13.5" fill="{b}" stroke="{a}" stroke-width="1"/>'
        )
    if shape == "grid":
        return (
            f'<rect width="64" height="64" fill="{b}"/>'
            f'<rect x="4" y="4" width="56" height="56" fill="none" stroke="{f}" stroke-width="0.9" stroke-opacity="0.35"/>'
            f'<rect x="4" y="4" width="12" height="12" fill="{a}"/>'
            f'<rect x="48" y="48" width="12" height="12" fill="{a}" fill-opacity="0.65"/>'
            f'<line x1="16" y1="4" x2="16" y2="60" stroke="{f}" stroke-width="0.8" stroke-opacity="0.32"/>'
            f'<line x1="48" y1="4" x2="48" y2="60" stroke="{f}" stroke-width="0.8" stroke-opacity="0.32"/>'
            f'<line x1="4" y1="16" x2="60" y2="16" stroke="{f}" stroke-width="0.8" stroke-opacity="0.32"/>'
            f'<line x1="4" y1="48" x2="60" y2="48" stroke="{f}" stroke-width="0.8" stroke-opacity="0.32"/>'
            f'<line x1="4" y1="32" x2="16" y2="32" stroke="{f}" stroke-width="0.8" stroke-opacity="0.32"/>'
            f'<line x1="32" y1="48" x2="32" y2="60" stroke="{f}" stroke-width="0.8" stroke-opacity="0.32"/>'
        )
    if shape == "sunburst":
        return (
            f'<rect width="64" height="64" fill="{b}"/>'
            f'<g stroke="{a}" stroke-width="1.35" stroke-linecap="butt">'
            '<line x1="49.5" y1="32" x2="60.5" y2="32"/>'
            '<line x1="47.2" y1="40.8" x2="56.7" y2="46.2"/>'
            '<line x1="40.8" y1="47.2" x2="46.2" y2="56.7"/>'
            '<line x1="32" y1="49.5" x2="32" y2="60.5"/>'
            '<line x1="23.2" y1="47.2" x2="17.8" y2="56.7"/>'
            '<line x1="16.8" y1="40.8" x2="7.3" y2="46.2"/>'
            '<line x1="14.5" y1="32" x2="3.5" y2="32"/>'
            '<line x1="16.8" y1="23.2" x2="7.3" y2="17.8"/>'
            '<line x1="23.2" y1="16.8" x2="17.8" y2="7.3"/>'
            '<line x1="32" y1="14.5" x2="32" y2="3.5"/>'
            '<line x1="40.8" y1="16.8" x2="46.2" y2="7.3"/>'
            '<line x1="47.2" y1="23.2" x2="56.7" y2="17.8"/>'
            "</g>"
            f'<circle cx="32" cy="32" r="15.5" fill="{b}" stroke="{f}" stroke-width="0.85" stroke-opacity="0.45"/>'
            f'<circle cx="32" cy="19.5" r="1.5" fill="{a}"/>'
        )
    if shape == "tanzaku":
        return (
            f'<rect width="64" height="64" fill="{b}"/>'
            f'<line x1="8" y1="6" x2="8" y2="58" stroke="{f}" stroke-width="0.65" stroke-opacity="0.22"/>'
            f'<line x1="56" y1="6" x2="56" y2="58" stroke="{f}" stroke-width="0.65" stroke-opacity="0.22"/>'
            f'<rect x="14" y="5" width="36" height="54" fill="none" stroke="{a}" stroke-width="1.6"/>'
            f'<line x1="18" y1="12" x2="46" y2="12" stroke="{f}" stroke-width="0.85" stroke-opacity="0.48"/>'
            f'<line x1="18" y1="52" x2="46" y2="52" stroke="{f}" stroke-width="0.85" stroke-opacity="0.48"/>'
            f'<circle cx="32" cy="8.5" r="1.2" fill="{a}"/>'
        )

    return (
        f'<rect width="64" height="64" fill="{b}"/>'
        f'<circle cx="34" cy="30" r="21" fill="{a}" fill-opacity="0.18" stroke="{a}" stroke-width="2"/>'
        f'<circle cx="29" cy="34" r="18" fill="{b}" stroke="{f}" stroke-width="0.75" stroke-opacity="0.32"/>'
        f'<circle cx="50" cy="14" r="1.8" fill="{a}"/>'
    )


def render_crest_svg(art, size=56):
    data = art or {}
    try:
        px = int(size) or 56
    except (TypeError, ValueError):
        px = 56
    shape = _normalize_shape(data.get("shape"))
    bg = data.get("bg") or DEFAULT_BG
    fg = data.get("fg") or DEFAULT_FG
    ac = data.get("accent") or DEFAULT_AC
    label = str(data.get("mono") or data.get("abbr") or "音")
    is_jp = _has_japanese_or_symbol(label)
    length = len(label)
    fs = 26 if length <= 1 else (20 if length == 2 else 14)
    if shape in ("diamond", "tanzaku") and length >= 2:
        fs = 17 if length == 2 else 13
    ty = 32 + int(round(fs * 0.36))
    font_family = (
        "'Hiragino Mincho ProN', 'Yu Mincho', 'MS PMincho', Georgia, serif"
        if is_jp
        else "-apple-system, BlinkMacSystemFont, 'Helvetica Neue', Arial, sans-serif"
    )
    ls = ' letter-spacing="0.04em"' if (not is_jp and length >= 2) else ""

    return (
        f'<svg class="artist-crest" xmlns="http://www.w3.org/2000/svg" width="{px}" height="{px}" '
        f'viewBox="0 0 64 64" aria-hidden="true" focusable="false">'
        f"{_motif_markup(shape, bg, fg, ac)}"
        f'<text x="32" y="{ty}" text-anchor="middle" font-size="{fs}" font-weight="700"{ls} '
        f'fill="{_esc_attr(fg)}" font-family="{font_family}">{_esc_attr(label)}</text></svg>'
    )


def brand_seal_svg():
    return (
        '<svg class="brand-hanko" xmlns="http://www.w3.org/2000/svg" width="20" height="20" '
        'viewBox="0 0 20 20" aria-hidden="true" focusable="false">'
        '<path d="M2.5 1h15L19 2.5v15L17.5 19h-15L1 17.5v-15z" fill="#B8292F"/>'
        '<rect x="9.2" y="3.6" width="1.6" height="1.8" fill="#F9F8F4"/>'
        '<rect x="5" y="6" width="10" height="1.4" fill="#F9F8F4"/>'
        '<rect x="6.8" y="7.8" width="1.4" height="1.8" fill="#F9F8F4"/>'
        '<rect x="11.8" y="7.8" width="1.4" height="1.8" fill="#F9F8F4"/>'
        '<rect x="4" y="10" width="12" height="1.4" fill="#F9F8F4"/>'
        '<rect x="6.2" y="12.3" width="7.6" height="4.2" fill="none" stroke="#F9F8F4" stroke-width="1.3"/>'
        '<rect x="6.5" y="14" width="7" height="1" fill="#F9F8F4"/>'
        "</svg>"
    )
