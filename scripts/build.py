#!/usr/bin/env python3
"""Build self-contained index.html and zero-JS printable guide.html from data/*.json and src/*."""

import argparse
import html
import json
import os
import re
import subprocess
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
SRC_DIR = os.path.join(ROOT, "src")
OUT_DIR = ROOT

MONTHS_SHORT = [
    "JAN", "FEB", "MAR", "APR", "MAY", "JUN",
    "JUL", "AUG", "SEP", "OCT", "NOV", "DEC",
]

HOLIDAYS_2027 = {
    "2027-03-21": "Vernal Equinox",
    "2027-03-22": "Equinox Observed",
    "2027-04-29": "Showa Day · GW",
    "2027-04-30": "Golden Week",
    "2027-05-01": "Golden Week",
    "2027-05-02": "Golden Week",
    "2027-05-03": "Constitution Day · GW",
    "2027-05-04": "Greenery Day · GW",
    "2027-05-05": "Children's Day · GW",
}

FAVICON_HREF = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E"
    "%3Crect width='32' height='32' rx='4' fill='%23F9F8F4'/%3E"
    "%3Crect x='3' y='3' width='26' height='26' rx='2' fill='none' stroke='%23B8292F' stroke-width='2.5'/%3E"
    "%3Cpath d='M9 9l7 14 7-14h-3.6L16 16.5 12.6 9H9z' fill='%23B8292F'/%3E"
    "%3C/svg%3E"
)


def read_text(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def write_text(path, content):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def esc(val):
    return html.escape(str(val or ""), quote=True)


def safe_url(url):
    u = str(url or "").strip()
    if u.startswith("https://") or u.startswith("http://"):
        return u
    return ""


def format_date_heading(date_str, dow):
    parts = str(date_str or "").split("-")
    if len(parts) != 3:
        return str(date_str or "")
    try:
        m_idx = int(parts[1]) - 1
        mon = MONTHS_SHORT[m_idx] if 0 <= m_idx < 12 else parts[1]
    except ValueError:
        mon = parts[1]
    d = str(dow or "").upper()
    return f"{mon} {parts[2]}" + (f" · {d}" if d else "")


def is_gw(concert):
    if concert.get("is_gw"):
        return True
    d = str(concert.get("date") or "")
    return "2027-04-29" <= d <= "2027-05-05"


def is_holiday(concert):
    d = str(concert.get("date") or "")
    dow = str(concert.get("dow") or "").lower()
    return is_gw(concert) or dow == "sun" or d in HOLIDAYS_2027


def holiday_label(concert):
    d = str(concert.get("date") or "")
    if d in HOLIDAYS_2027:
        return HOLIDAYS_2027[d]
    if is_gw(concert):
        return "Golden Week"
    if str(concert.get("dow") or "").lower() == "sun":
        return "Sunday"
    return ""


def get_ticket_links(concert):
    links = []
    seen = set()
    for lk in concert.get("ticket_links") or []:
        if not isinstance(lk, dict):
            continue
        u = safe_url(lk.get("url"))
        if u and u not in seen:
            seen.add(u)
            links.append((lk.get("label") or "Tickets", u))
    u = safe_url(concert.get("ticket_url"))
    if u and u not in seen:
        seen.add(u)
        links.append((concert.get("ticket_label") or "Tickets", u))
    return links


def is_overseas(concert):
    if concert.get("overseas"):
        return True
    if "eplus.tickets" in str(concert.get("ticket_url") or "").lower():
        return True
    if "overseas" in str(concert.get("ticket_label") or "").lower():
        return True
    for lbl, u in get_ticket_links(concert):
        if "eplus.tickets" in u.lower() or "overseas" in lbl.lower():
            return True
    return False


def build_index_html(venues, concerts, tbd_tours, artists):
    tpl = read_text(os.path.join(SRC_DIR, "template.html"))
    css = read_text(os.path.join(SRC_DIR, "styles.css"))
    js = read_text(os.path.join(SRC_DIR, "app.js"))

    payload = {
        "venues": venues,
        "concerts": concerts,
        "tbd_tours": tbd_tours,
        "artists": artists,
    }
    json_str = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    json_str = json_str.replace("</script>", "<\\/script>").replace("</", "<\\/")
    data_js = f"window.__VKEI_DATA__ = {json_str};"

    out = tpl.replace("/* __INLINE_CSS__ */", css)
    out = out.replace("/* __INLINE_DATA__ */", data_js)
    out = out.replace("/* __INLINE_JS__ */", js)

    out_path = os.path.join(OUT_DIR, "index.html")
    write_text(out_path, out)
    return out_path


def artist_for(artists, band):
    return artists.get(str(band or "").strip().lower())


def _hash_str(s):
    h = 0
    for ch in s:
        for unit in _utf16_units(ch):
            h = (h * 31 + unit) % 2147483647
    return h


def _utf16_units(ch):
    cp = ord(ch)
    if cp < 0x10000:
        return [cp]
    cp -= 0x10000
    return [0xD800 + (cp >> 10), 0xDC00 + (cp & 0x3FF)]


CREST_PALETTE = [
    ("#1E1C1A", "#F4EFE6", "#B8292F"),
    ("#223042", "#F4EFE6", "#D9A441"),
    ("#3D2332", "#F4EFE6", "#E0565B"),
    ("#28362B", "#F4EFE6", "#C9B36B"),
    ("#7C5828", "#FBF6EA", "#1E1C1A"),
    ("#B8292F", "#FBF6EA", "#1E1C1A"),
]
CREST_SHAPES = ["diamond", "seal", "crest", "slash", "frame"]


def _auto_abbr(band):
    cleaned = re.sub(r"[^A-Za-z0-9\u3040-\u30ff\u4e00-\u9fff ]", " ", str(band or "").strip())
    words = [w for w in cleaned.split() if w]
    out = ""
    for w in words:
        if len(out) >= 2:
            break
        out += w[0].upper()
    if len(out) == 1 and words and len(words[0]) > 1:
        out += words[0][1].lower()
    return out or "?"


def crest_svg(artists, band, size):
    art = artist_for(artists, band) or {}
    h = _hash_str(str(band or "").strip().lower())
    pal = CREST_PALETTE[h % len(CREST_PALETTE)]
    shape = art.get("shape") or CREST_SHAPES[h % len(CREST_SHAPES)]
    bg = art.get("bg") or pal[0]
    fg = art.get("fg") or pal[1]
    ac = art.get("accent") or pal[2]
    label = str(art.get("mono") or art.get("abbr") or _auto_abbr(band))
    fs = 22 if len(label) <= 1 else (17 if len(label) == 2 else 12)
    ty = 22 + int(round(fs * 0.36))
    if shape == "seal":
        bg_shape = (
            f'<circle cx="22" cy="22" r="21" fill="{esc(bg)}"/>'
            f'<circle cx="22" cy="22" r="17" fill="none" stroke="{esc(ac)}" stroke-width="1.5"/>'
        )
    elif shape == "crest":
        bg_shape = (
            f'<path d="M3 3h38v22c0 9-9 14-19 17C12 39 3 34 3 25z" fill="{esc(bg)}"/>'
            f'<path d="M7 7h30v18c0 6-7 10-15 13C14 35 7 31 7 25z" fill="none" stroke="{esc(ac)}" stroke-width="1.5"/>'
        )
    elif shape == "slash":
        bg_shape = (
            f'<rect width="44" height="44" fill="{esc(bg)}"/>'
            f'<polygon points="28,0 44,0 44,16" fill="{esc(ac)}"/>'
            f'<polygon points="0,44 0,32 12,44" fill="{esc(ac)}"/>'
        )
    elif shape == "frame":
        bg_shape = (
            f'<rect width="44" height="44" fill="{esc(bg)}"/>'
            f'<rect x="4" y="4" width="36" height="36" fill="none" stroke="{esc(ac)}" stroke-width="1.5"/>'
        )
    else:
        bg_shape = (
            f'<polygon points="22,1 43,22 22,43 1,22" fill="{esc(bg)}"/>'
            f'<polygon points="22,6 38,22 22,38 6,22" fill="none" stroke="{esc(ac)}" stroke-width="1.5"/>'
        )
    return (
        f'<svg class="artist-crest" xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="0 0 44 44" aria-hidden="true" focusable="false">{bg_shape}'
        f'<text x="22" y="{ty}" text-anchor="middle" font-size="{fs}" font-weight="700" fill="{esc(fg)}" '
        f'font-family="-apple-system,BlinkMacSystemFont,Hiragino Kaku Gothic ProN,Hiragino Sans,Yu Gothic,sans-serif">'
        f"{esc(label)}</text></svg>"
    )


def badge_html(artists, band, size):
    art = artist_for(artists, band) or {}
    img = str(art.get("image") or "")
    if img.startswith("assets/artists/"):
        inner = (
            f'<img class="artist-thumb" src="{esc(img)}" width="{size}" height="{size}" loading="lazy" alt="">'
        )
    else:
        inner = crest_svg(artists, band, size)
    return f'<span class="artist-badge" style="width:{size}px;height:{size}px">{inner}</span>'


def render_guide_rows(concerts_slice, venue_by_id, artists):
    parts = []
    current_date = None
    for c in concerts_slice:
        d = str(c.get("date") or "")
        if d != current_date:
            if current_date is not None:
                parts.append("</div>")
            current_date = d
            hol = is_holiday(c)
            hol_lbl = holiday_label(c)
            hdr_cls = "date-hdr is-holiday" if hol else "date-hdr"
            parts.append('<div class="date-group">')
            parts.append(
                f'<div class="{hdr_cls}">'
                f'<span>{esc(format_date_heading(d, c.get("dow")))}</span>'
                + (f'<span class="hdr-note">{esc(hol_lbl)}</span>' if hol_lbl else "")
                + "</div>"
            )

        v = venue_by_id.get(c.get("venue_id"), {})
        start = str(c.get("start") or "").strip()
        open_t = str(c.get("open") or "").strip()
        start_disp = "TBA" if (not start or start.lower() == "tba") else start
        open_html = (
            f'<span class="t-open">op {esc(open_t)}</span>'
            if open_t and open_t.lower() != "tba"
            else ""
        )

        band = str(c.get("band") or "")
        band_jp = str(c.get("band_jp") or "")
        band_jp_html = (
            f' <span class="band-jp">{esc(band_jp)}</span>'
            if band_jp and band_jp != band
            else ""
        )
        title = str(c.get("title") or "").strip()
        title_html = f'<div class="g-title">{esc(title)}</div>' if title else ""

        v_name = v.get("name") or "Venue TBA"
        v_area = v.get("area") or ""
        v_city = v.get("city") or ""
        v_pref = v.get("prefecture") or ""
        loc = ", ".join(
            p for p in [
                v_area if v_area != v_city else "",
                v_city,
                v_pref if v_pref != v_city else "",
            ] if p
        )
        v_station = v.get("station") or ""
        notes = str(c.get("notes") or "").strip()
        price = str(c.get("price") or "").strip()
        status = str(c.get("status") or "").strip()
        is_sold_out = bool(c.get("sold_out") or "sold out" in status.lower())

        badges = []
        if is_overseas(c):
            badges.append('<span class="tag tag-accent">Overseas OK</span>')
        if c.get("fc_only"):
            badges.append('<span class="tag">FC Only</span>')
        if is_sold_out:
            badges.append('<span class="tag">Sold Out</span>')
        elif status and status.lower() not in ("confirmed", "on sale", "available"):
            badges.append(f'<span class="tag">{esc(status)}</span>')

        links = get_ticket_links(c)
        links_html = ""
        if links:
            link_items = []
            for lbl, u in links:
                ov_cls = (
                    "tkt-a is-accent"
                    if ("eplus.tickets" in u.lower() or "overseas" in lbl.lower())
                    else "tkt-a"
                )
                link_items.append(
                    f'<a class="{ov_cls}" href="{esc(u)}" target="_blank" rel="noopener noreferrer">{esc(lbl)}</a>'
                )
            links_html = '<div class="g-links">' + "".join(link_items) + "</div>"

        parts.append(
            '<article class="g-row">'
            f'<div class="g-time"><span class="t-start">{esc(start_disp)}</span>{open_html}</div>'
            + badge_html(artists, band, 32)
            + '<div class="g-body">'
            f'<div class="g-band">{esc(band)}{band_jp_html}</div>'
            f"{title_html}"
            f'<div class="g-venue"><strong>{esc(v_name)}</strong>'
            + (f" · {esc(loc)}" if loc else "")
            + (f'<div class="g-station">{esc(v_station)}</div>' if v_station else "")
            + "</div>"
            + (f'<div class="g-notes">{esc(notes)}</div>' if notes else "")
            + (
                '<div class="g-meta">'
                + (f'<span class="g-price">{esc(price)}</span>' if price else "")
                + "".join(badges)
                + "</div>"
                if (price or badges)
                else ""
            )
            + links_html
            + "</div>"
            "</article>"
        )

    if current_date is not None:
        parts.append("</div>")
    return "\n".join(parts)


def build_guide_html(venues, concerts, tbd_tours, artists):
    venue_by_id = {v["id"]: v for v in venues if v.get("id")}

    march_concerts = [c for c in concerts if str(c.get("date") or "").startswith("2027-03-")]
    aprmay_concerts = [c for c in concerts if str(c.get("date") or "") >= "2027-04-01"]

    real_venues = [v for v in venues if not v.get("tba") and v.get("lat") is not None and v.get("lng") is not None]
    venues_by_region = {}
    for v in real_venues:
        reg = v.get("region") or "Other"
        venues_by_region.setdefault(reg, []).append(v)

    venue_ref_parts = []
    for reg in sorted(venues_by_region.keys()):
        v_list = sorted(venues_by_region[reg], key=lambda x: (x.get("city") or "", x.get("name") or ""))
        venue_ref_parts.append(f'<h3 class="reg-head">{esc(reg)} ({len(v_list)})</h3>')
        for v in v_list:
            v_name = v.get("name") or ""
            v_jp = v.get("name_jp") or ""
            jp_str = f" ({v_jp})" if v_jp and v_jp != v_name else ""
            loc = ", ".join(p for p in [v.get("area") or "", v.get("city") or "", v.get("prefecture") or ""] if p)
            lat = v.get("lat")
            lng = v.get("lng")
            apple_u = f"https://maps.apple.com/?ll={lat},{lng}&q={urllib.parse.quote(v_name)}"
            google_u = f"https://www.google.com/maps/search/?api=1&query={lat},{lng}"
            venue_ref_parts.append(
                '<div class="v-item">'
                f'<div class="v-name">{esc(v_name)}{esc(jp_str)} <span class="v-loc">— {esc(loc)}</span></div>'
                + (f'<div class="v-meta">Station: {esc(v.get("station"))}</div>' if v.get("station") else "")
                + (f'<div class="v-meta">Address: {esc(v.get("address"))}</div>' if v.get("address") else "")
                + f'<div class="v-links"><a href="{esc(apple_u)}">Apple Maps</a> · <a href="{esc(google_u)}">Google Maps</a></div>'
                + "</div>"
            )

    tbd_parts = []
    for t in tbd_tours:
        u = safe_url(t.get("url"))
        cities = ", ".join(t.get("cities") or [])
        win = " · ".join(p for p in [t.get("window") or "", cities] if p)
        jp = f" ({t['band_jp']})" if t.get("band_jp") and t.get("band_jp") != t.get("band") else ""
        tbd_parts.append(
            '<article class="tbd-item">'
            + badge_html(artists, t.get("band"), 32)
            + '<div class="tbd-body">'
            f'<div class="tbd-head">{esc(t.get("band"))}{esc(jp)}'
            + (f' — {esc(t.get("title"))}' if t.get("title") else "")
            + "</div>"
            + (f'<div class="tbd-win">{esc(win)}</div>' if win else "")
            + (f'<div class="tbd-notes">{esc(t.get("notes"))}</div>' if t.get("notes") else "")
            + (f'<div class="tbd-url"><a href="{esc(u)}" target="_blank" rel="noopener noreferrer">{esc(u)}</a></div>' if u else "")
            + "</div></article>"
        )

    guide_css = """
:root {
  --bg: #F9F8F4;
  --surface: #FFFFFF;
  --surface-alt: #F1EEE8;
  --hairline: #E2DDD3;
  --hairline-strong: #C9C1B4;
  --ink: #181716;
  --secondary: #57534E;
  --muted: #736E67;
  --accent: #B8292F;
  --accent-bg: #FDF2F2;
  --accent-ink: #991F24;
  --font-sans: -apple-system, BlinkMacSystemFont, "Hiragino Kaku Gothic ProN", "Hiragino Sans", "Yu Gothic", sans-serif;
}
*, *::before, *::after { box-sizing: border-box; }
body {
  margin: 0;
  background-color: var(--bg);
  color: var(--ink);
  font-family: var(--font-sans);
  font-size: 14px;
  line-height: 1.45;
  font-variant-numeric: tabular-nums;
}
a { color: var(--accent-ink); text-decoration: none; }
a:hover { text-decoration: underline; }
.wrap { width: 100%; max-width: 920px; margin: 0 auto; padding: 0 14px; }
.topbar {
  border-bottom: 1px solid var(--hairline-strong);
  background-color: var(--bg);
  padding: 10px 0;
}
.top-title { font-size: 16px; font-weight: 700; margin: 0; }
.top-sub { font-size: 12px; color: var(--secondary); margin: 2px 0 6px; }
.top-nav a {
  display: inline-block;
  font-size: 12px;
  font-weight: 600;
  padding: 3px 8px;
  margin-right: 6px;
  margin-bottom: 4px;
  border: 1px solid var(--hairline-strong);
  border-radius: 3px;
  background-color: var(--surface);
  color: var(--ink);
}
h2 {
  font-size: 15px;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  border-bottom: 2px solid var(--ink);
  padding-bottom: 4px;
  margin: 22px 0 8px;
}
.date-hdr {
  display: -webkit-box;
  display: -ms-flexbox;
  display: flex;
  -webkit-box-pack: justify;
  -ms-flex-pack: justify;
  justify-content: space-between;
  background-color: var(--surface-alt);
  border-top: 1px solid var(--hairline-strong);
  border-bottom: 1px solid var(--hairline);
  padding: 4px 8px;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.05em;
  text-transform: uppercase;
}
.date-hdr.is-holiday {
  background-color: var(--accent-bg);
  color: var(--accent-ink);
  border-top-color: var(--accent);
}
.g-row {
  display: -webkit-box;
  display: -ms-flexbox;
  display: flex;
  -webkit-box-align: start;
  -ms-flex-align: start;
  align-items: flex-start;
  padding: 8px 4px;
  border-bottom: 1px solid var(--hairline);
  page-break-inside: avoid;
  break-inside: avoid;
}
.g-time { width: 56px; -ms-flex-negative: 0; flex-shrink: 0; padding-right: 8px; }
.t-start { display: block; font-size: 13px; font-weight: 700; }
.t-open { display: block; font-size: 10px; color: var(--muted); }
.g-body { -webkit-box-flex: 1; -ms-flex: 1 1 auto; flex: 1 1 auto; min-width: 0; }
.g-band { font-size: 14px; font-weight: 700; }
.band-jp { font-size: 11px; font-weight: 500; color: var(--secondary); }
.g-title { font-size: 12px; color: var(--secondary); }
.g-venue { font-size: 12px; margin-top: 2px; }
.g-station { font-size: 11px; color: var(--muted); }
.g-notes { font-size: 11px; color: var(--secondary); margin-top: 2px; }
.g-meta { margin-top: 3px; font-size: 11px; }
.g-price { color: var(--secondary); margin-right: 6px; }
.tag {
  display: inline-block;
  font-size: 10px;
  font-weight: 700;
  padding: 1px 5px;
  border: 1px solid var(--hairline-strong);
  border-radius: 3px;
  margin-right: 4px;
}
.tag-accent { border-color: var(--accent); color: var(--accent-ink); background-color: var(--accent-bg); }
.g-links { margin-top: 4px; }
.tkt-a {
  display: inline-block;
  font-size: 11px;
  font-weight: 600;
  padding: 2px 6px;
  margin-right: 5px;
  margin-bottom: 3px;
  border: 1px solid var(--hairline-strong);
  border-radius: 3px;
  background-color: var(--surface);
  color: var(--ink);
}
.tkt-a.is-accent { border-color: var(--accent); background-color: var(--accent-bg); color: var(--accent-ink); }
.tbd-item, .v-item {
  padding: 7px 4px;
  border-bottom: 1px solid var(--hairline);
  page-break-inside: avoid;
  break-inside: avoid;
}
.tbd-item { display: -webkit-box; display: -ms-flexbox; display: flex; -webkit-box-align: start; -ms-flex-align: start; align-items: flex-start; }
.tbd-body { -webkit-box-flex: 1; -ms-flex: 1 1 auto; flex: 1 1 auto; min-width: 0; }
.artist-badge {
  display: block;
  overflow: hidden;
  border: 1px solid var(--hairline-strong);
  border-radius: 4px;
  background-color: var(--surface-alt);
  margin-right: 8px;
  -ms-flex-negative: 0;
  flex-shrink: 0;
  line-height: 0;
}
.artist-thumb, .artist-crest { display: block; width: 100%; height: 100%; border: 0; -o-object-fit: cover; object-fit: cover; }
.tbd-head, .v-name { font-size: 13px; font-weight: 700; }
.v-loc { font-weight: 500; color: var(--secondary); }
.tbd-win { font-size: 11px; font-weight: 600; color: var(--accent-ink); }
.tbd-notes, .v-meta { font-size: 11px; color: var(--secondary); }
.tbd-url, .v-links { font-size: 11px; margin-top: 2px; word-break: break-all; }
.reg-head { font-size: 13px; color: var(--accent-ink); margin: 14px 0 4px; border-bottom: 1px solid var(--hairline); padding-bottom: 2px; }
footer { margin: 24px 0 30px; font-size: 11px; color: var(--muted); border-top: 1px solid var(--hairline); padding-top: 10px; }
@media print {
  body { background-color: #FFFFFF; color: #000000; font-size: 10pt; }
  .no-print { display: none !important; }
  .wrap { max-width: none; padding: 0; }
  .date-hdr { background-color: #EFEFEF !important; color: #000000 !important; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  .date-hdr.is-holiday { border-top: 1.5pt solid #B8292F; color: #B8292F !important; }
  a { color: #000000; text-decoration: underline; }
}
""".strip()

    guide_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>V-KEI ’27 · Printable Concert &amp; Venue Guide (Zero-JS)</title>
  <meta name="description" content="Complete printable zero-JavaScript Japan Visual Kei concert schedule (219 concerts) and venue station reference for March and April–May 2027.">
  <link rel="icon" type="image/svg+xml" href="{FAVICON_HREF}">
  <style>
{guide_css}
  </style>
</head>
<body>
  <header class="topbar">
    <div class="wrap">
      <h1 class="top-title">V-KEI ’27 · Printable Concert &amp; Venue Guide</h1>
      <p class="top-sub">{len(concerts)} confirmed concerts · {len(tbd_tours)} TBD tours · {len(real_venues)} mapped venues · All times JST · Zero-JS</p>
      <nav class="top-nav no-print" aria-label="Guide sections">
        <a href="index.html">← Interactive App</a>
        <a href="#march">March ({len(march_concerts)})</a>
        <a href="#aprmay">Apr–May &amp; GW ({len(aprmay_concerts)})</a>
        <a href="#tbd">TBD Tours ({len(tbd_tours)})</a>
        <a href="#venues">Venue &amp; Station Reference ({len(real_venues)})</a>
      </nav>
    </div>
  </header>

  <main class="wrap">
    <section id="march" aria-labelledby="h-march">
      <h2 id="h-march">March 2027 ({len(march_concerts)} shows)</h2>
      {render_guide_rows(march_concerts, venue_by_id, artists)}
    </section>

    <section id="aprmay" aria-labelledby="h-aprmay">
      <h2 id="h-aprmay">April 19 – May 2027 &amp; Golden Week ({len(aprmay_concerts)} shows)</h2>
      {render_guide_rows(aprmay_concerts, venue_by_id, artists)}
    </section>

    <section id="tbd" aria-labelledby="h-tbd">
      <h2 id="h-tbd">Announced / TBD Dates &amp; Tours ({len(tbd_tours)})</h2>
      {"".join(tbd_parts)}
    </section>

    <section id="venues" aria-labelledby="h-venues">
      <h2 id="h-venues">Venue &amp; Station Reference ({len(real_venues)} venues)</h2>
      {"".join(venue_ref_parts)}
    </section>

    <footer>
      Times are Japan Standard Time (JST). Most Japanese live houses collect a separate ¥600 drink fee in cash at entry.
    </footer>
  </main>
</body>
</html>
"""
    out_path = os.path.join(OUT_DIR, "guide.html")
    write_text(out_path, guide_html)
    return out_path


def check_css_ios12(css_text, label):
    errors = []
    # Check forbidden properties/functions
    rules = [
        (r"(?:^|[;{\s])(?:row-|column-)?gap\s*:", "CSS gap / row-gap / column-gap"),
        (r"\bclamp\s*\(", "CSS clamp()"),
        (r"(?<![a-zA-Z0-9_-])min\s*\(", "CSS min()"),
        (r"(?<![a-zA-Z0-9_-])max\s*\(", "CSS max()"),
        (r"\baspect-ratio\s*:", "CSS aspect-ratio"),
        (r"\bcolor-mix\s*\(", "CSS color-mix()"),
        (r":has\s*\(", "CSS :has()"),
        (r":is\s*\(", "CSS :is()"),
        (r":where\s*\(", "CSS :where()"),
        (r"\b\d+(?:\.\d+)?(?:dvh|svh|lvh)\b", "CSS dvh/svh/lvh units"),
        (r"(?:^|[;{\s])inset\s*:", "CSS inset property"),
    ]
    for pattern, desc in rules:
        m = re.search(pattern, css_text, flags=re.IGNORECASE | re.MULTILINE)
        if m:
            errors.append(f"{label}: forbidden {desc} near {m.group(0).strip()!r}")
    return errors


def check_es5_js(js_text):
    errors = []
    # Strip single-line and multi-line comments for regex checking
    stripped = re.sub(r"/\*[\s\S]*?\*/", "", js_text)
    stripped = re.sub(r"(?m)//.*$", "", stripped)
    # Strip single-quoted and double-quoted strings so prose doesn't false-positive
    stripped_no_str = re.sub(r"'(?:\\.|[^'\\])*'", "''", stripped)
    stripped_no_str = re.sub(r'"(?:\\.|[^"\\])*"', '""', stripped_no_str)

    rules = [
        (r"\blet\b", "ES6 let"),
        (r"\bconst\b", "ES6 const"),
        (r"=>", "ES6 arrow function =>"),
        (r"`", "ES6 template literal backtick"),
        (r"\bclass\s+[A-Za-z_$]", "ES6 class"),
        (r"for\s*\([^)]*\bof\b", "ES6 for..of"),
        (r"\?\?", "ES2020 nullish coalescing ??"),
        (r"\?\.", "ES2020 optional chaining ?."),
        (r"\.at\s*\(", "ES2022 .at()"),
        (r"\bURLSearchParams\b", "URLSearchParams"),
    ]
    for pattern, desc in rules:
        m = re.search(pattern, stripped_no_str)
        if m:
            errors.append(f"src/app.js: forbidden {desc} ({m.group(0)!r})")
    return errors


def check_artists(artists, concerts, tbd_tours):
    errors = []
    for c in concerts:
        key = str(c.get("band") or "").strip().lower()
        if key not in artists:
            errors.append(f"artists.json missing band key {key!r}")
    for t in tbd_tours:
        key = str(t.get("band") or "").strip().lower()
        if key not in artists:
            errors.append(f"artists.json missing TBD band key {key!r}")
    for key, art in artists.items():
        img = art.get("image")
        if not img:
            continue
        if str(img).lower().endswith(".webp"):
            errors.append(f"artist image {img} must not be .webp")
        path = os.path.join(ROOT, img.replace("/", os.sep))
        if not os.path.isfile(path):
            errors.append(f"artist image missing on disk: {img}")
            continue
        with open(path, "rb") as f:
            if f.read(2) != b"\xff\xd8":
                errors.append(f"artist image is not a JPEG: {img}")
    return list(dict.fromkeys(errors))


def run_checks(venues, concerts, tbd_tours, artists, index_path, guide_path):
    errors = []
    errors.extend(check_artists(artists, concerts, tbd_tours))
    forbidden_tile_host = "carto" + "cdn"

    if len(concerts) != 219:
        errors.append(f"Expected 219 concerts, got {len(concerts)}")
    if len(tbd_tours) != 4:
        errors.append(f"Expected 4 TBD tours, got {len(tbd_tours)}")

    venue_by_id = {v["id"]: v for v in venues if v.get("id")}
    for c in concerts:
        vid = c.get("venue_id")
        if not vid or vid not in venue_by_id:
            errors.append(f"Concert {c.get('id')} has invalid venue_id: {vid!r}")

    for v in venues:
        if v.get("tba"):
            if v.get("lat") is not None or v.get("lng") is not None:
                errors.append(f"TBA venue {v.get('id')} must have null lat/lng")
        else:
            if v.get("lat") is None or v.get("lng") is None:
                errors.append(f"Real venue {v.get('id')} missing coordinates")
            if not str(v.get("station") or "").strip():
                errors.append(f"Real venue {v.get('id')} missing nearest station")

    index_html = read_text(index_path)
    guide_html = read_text(guide_path)
    styles_css = read_text(os.path.join(SRC_DIR, "styles.css"))
    app_js = read_text(os.path.join(SRC_DIR, "app.js"))
    tpl_html = read_text(os.path.join(SRC_DIR, "template.html"))

    for name, content in [
        ("src/template.html", tpl_html),
        ("src/styles.css", styles_css),
        ("src/app.js", app_js),
        ("index.html", index_html),
        ("guide.html", guide_html),
    ]:
        if forbidden_tile_host in content.lower():
            errors.append(f"{name}: contains forbidden tile host")
        if "fonts.googleapis.com" in content.lower() or "fonts.gstatic.com" in content.lower():
            errors.append(f"{name}: contains Google Fonts reference")

    if "<script" in guide_html.lower():
        errors.append("guide.html: must have 0 <script> tags")
    if "@media print" not in guide_html:
        errors.append("guide.html: missing @media print rules")

    for name, content in [("index.html", index_html), ("guide.html", guide_html)]:
        if 'rel="icon"' not in content or "data:image/svg+xml" not in content:
            errors.append(f"{name}: missing inline SVG favicon <link rel=\"icon\">")

    if "window.__VKEI_DATA__" not in index_html:
        errors.append("index.html: missing embedded window.__VKEI_DATA__")

    errors.extend(check_css_ios12(styles_css, "src/styles.css"))
    m_guide_style = re.search(r"<style>([\s\S]*?)</style>", guide_html, re.IGNORECASE)
    if m_guide_style:
        errors.extend(check_css_ios12(m_guide_style.group(1), "guide.html <style>"))

    errors.extend(check_es5_js(app_js))

    proc = subprocess.run(
        ["node", "--check", os.path.join(SRC_DIR, "app.js")],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        errors.append(f"node --check src/app.js failed: {proc.stderr.strip()}")

    return errors


def main():
    global DATA_DIR, OUT_DIR
    parser = argparse.ArgumentParser(description="Build V-KEI '27 index.html and guide.html")
    parser.add_argument("--check", action="store_true", help="Run validation checks after building")
    parser.add_argument("--data-dir", default=None, help="Override data directory (testing)")
    parser.add_argument("--out-dir", default=None, help="Override output directory for index.html/guide.html (testing)")
    args = parser.parse_args()
    if args.data_dir:
        DATA_DIR = os.path.abspath(args.data_dir)
    if args.out_dir:
        OUT_DIR = os.path.abspath(args.out_dir)
        os.makedirs(OUT_DIR, exist_ok=True)

    venues = load_json(os.path.join(DATA_DIR, "venues.json"))
    concerts = load_json(os.path.join(DATA_DIR, "concerts.json"))
    tbd_tours = load_json(os.path.join(DATA_DIR, "tbd_tours.json"))
    artists = load_json(os.path.join(DATA_DIR, "artists.json"))

    index_path = build_index_html(venues, concerts, tbd_tours, artists)
    guide_path = build_guide_html(venues, concerts, tbd_tours, artists)
    print(f"Built {index_path} ({os.path.getsize(index_path)} bytes)")
    print(f"Built {guide_path} ({os.path.getsize(guide_path)} bytes)")

    if args.check:
        errors = run_checks(venues, concerts, tbd_tours, artists, index_path, guide_path)
        if errors:
            print("CHECKS FAILED:", file=sys.stderr)
            for err in errors:
                print(f"  - {err}", file=sys.stderr)
            sys.exit(1)
        print(
            f"ALL CHECKS PASSED: {len(concerts)} concerts, {len(tbd_tours)} TBD tours, "
            f"{len(venues)} venues, 0 <script> in guide.html, iOS-12 CSS & ES5 OK."
        )


if __name__ == "__main__":
    main()
