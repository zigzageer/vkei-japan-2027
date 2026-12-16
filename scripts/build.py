#!/usr/bin/env python3
"""Build self-contained index.html and zero-JS printable zine guide.html from data/*.json and src/*."""

import argparse
import html
import json
import os
import re
import subprocess
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from scripts import emblem_svg  # noqa: E402

DATA_DIR = os.path.join(ROOT, "data")
SRC_DIR = os.path.join(ROOT, "src")
OUT_DIR = ROOT

MONTHS_SHORT = [
    "JAN", "FEB", "MAR", "APR", "MAY", "JUN",
    "JUL", "AUG", "SEP", "OCT", "NOV", "DEC",
]

DOW_KANJI = {
    "mon": "月",
    "tue": "火",
    "wed": "水",
    "thu": "木",
    "fri": "金",
    "sat": "土",
    "sun": "日",
}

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

VENUE_HOSTS = {
    "hamashobo.com",
    "liquidroom.net",
    "ruido.org",
    "yokohamabaysis.com",
    "black-hole.jp",
    "gorillahall.jp",
}

PROMOTER_HOSTS = {
    "sundayfolk.com",
    "kyodo-tohoku.com",
    "fmniigata.com",
}

FAVICON_HREF = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E"
    "%3Crect width='32' height='32' rx='4' fill='%23F2ECE1'/%3E"
    "%3Crect x='3' y='3' width='26' height='26' rx='2' fill='none' stroke='%23C41E28' stroke-width='2.5'/%3E"
    "%3Cpath d='M9 9l7 14 7-14h-3.6L16 16.5 12.6 9H9z' fill='%23C41E28'/%3E"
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


def _extract_host(url):
    parsed = urllib.parse.urlparse(url)
    host = (parsed.netloc or "").lower()
    if host.startswith("www."):
        host = host[4:]
    return host


def _extract_path(url):
    parsed = urllib.parse.urlparse(url)
    return (parsed.path or "/").lower()


def classify_ticket_label(raw_label, url):
    host = _extract_host(url)
    path = _extract_path(url)
    raw = str(raw_label or "").strip()

    if host == "eplus.tickets" or host.endswith(".eplus.tickets"):
        return "e+ Overseas"
    if host == "eplus.jp" or host.endswith(".eplus.jp"):
        return "e+"
    if host == "livepocket.jp" or host.endswith(".livepocket.jp"):
        return "LivePocket"
    if host == "tiget.net" or host.endswith(".tiget.net"):
        return "TIGET"
    if host == "pia.jp" or host.endswith(".pia.jp"):
        return "Pia"
    if host == "l-tike.com" or host.endswith(".l-tike.com"):
        return "Lawson"
    if host == "bitfan.id" or host.endswith(".bitfan.id"):
        return "Bitfan"
    if host == "diskgarage.com" or host.endswith(".diskgarage.com"):
        return "Disk Garage"
    if host == "ticketdive.com" or host.endswith(".ticketdive.com"):
        return "TicketDive"
    if host == "shop.mu-mo.net":
        return "mu-mo"
    if host == "visunavi.com" or host.endswith(".visunavi.com"):
        return "VISUNAVI"
    if host == "vk.gy":
        return "vk.gy"
    if host in PROMOTER_HOSTS:
        return "Promoter"
    if host in VENUE_HOSTS:
        return "Venue"
    if host in ("x.com", "twitter.com"):
        return "X"
    if host == "pbs.twimg.com":
        return "Poster"

    if not raw or raw.lower() in ("official", "tickets"):
        if "/liveschedule" in path or "/schedule" in path or path.startswith("/live"):
            return "Schedule"
        if "/news" in path or "/post-" in path:
            return "Info"
        return raw or "Official"
    return raw


def get_ticket_links(concert):
    raw_list = []
    seen_urls = set()
    for lk in concert.get("ticket_links") or []:
        if not isinstance(lk, dict):
            continue
        u = safe_url(lk.get("url"))
        if u and u not in seen_urls:
            seen_urls.add(u)
            raw_list.append((lk.get("label") or "", u))
    u = safe_url(concert.get("ticket_url"))
    if u and u not in seen_urls:
        seen_urls.add(u)
        raw_list.append((concert.get("ticket_label") or "", u))

    links = []
    used_labels = set()
    for raw_lbl, u in raw_list:
        lbl = classify_ticket_label(raw_lbl, u)
        key = lbl.lower()
        if key in used_labels:
            path = _extract_path(u)
            host = _extract_host(u)
            if ("schedule" in path or "/live" in path) and "schedule" not in used_labels:
                alt = "Schedule"
            elif ("/news" in path or "/post-" in path) and "info" not in used_labels:
                alt = "Info"
            elif lbl != "Venue" and path in ("", "/") and "official" not in used_labels:
                alt = "Official"
            elif host and host.lower() not in used_labels:
                alt = host
            else:
                n = 2
                while f"{lbl} ({n})".lower() in used_labels:
                    n += 1
                alt = f"{lbl} ({n})"
            lbl = alt
            key = lbl.lower()
        used_labels.add(key)
        links.append((lbl, u))
    return links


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


def dow_kanji(dow):
    return DOW_KANJI.get(str(dow or "").strip().lower(), "")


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
    emblems_js = read_text(os.path.join(SRC_DIR, "emblems.js"))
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
    out = out.replace("/* __INLINE_EMBLEMS__ */", emblems_js)
    out = out.replace("/* __INLINE_JS__ */", js)

    out_path = os.path.join(OUT_DIR, "index.html")
    write_text(out_path, out)
    return out_path


def artist_for(artists, band):
    return artists.get(str(band or "").strip().lower())


def badge_html(artists, band, size, overlay_html=""):
    art = artist_for(artists, band) or {}
    img = str(art.get("image") or "")
    if img.startswith("assets/artists/"):
        inner = (
            f'<img class="artist-thumb" src="{esc(img)}" width="{size}" height="{size}" loading="lazy" alt="">'
        )
    else:
        inner = emblem_svg.render_crest_svg(art, size)
    return f'<span class="artist-badge" style="width:{size}px;height:{size}px">{inner}{overlay_html}</span>'


def render_guide_date_header(date_str, dow, hol, hol_lbl, show_count):
    parts = str(date_str or "").split("-")
    year_str = parts[0] if len(parts) == 3 else "2027"
    day_num = parts[2] if len(parts) == 3 else str(date_str or "")
    try:
        m_idx = int(parts[1]) - 1 if len(parts) == 3 else -1
    except ValueError:
        m_idx = -1
    mon = MONTHS_SHORT[m_idx] if 0 <= m_idx < 12 else ""
    d_upper = str(dow or "").upper()
    mon_dow = f"{mon} {year_str}" + (f" · {d_upper}" if d_upper else "")
    kanji = dow_kanji(dow)

    hdr_cls = "date-hdr is-holiday" if hol else "date-hdr"
    kanji_cls = "date-kanji is-holiday" if hol else "date-kanji"
    kanji_html = f'<span class="{kanji_cls}">{esc(kanji)}</span>' if kanji else ""
    note_html = f'<span class="hdr-note">{esc(hol_lbl)}</span>' if hol_lbl else ""
    count_lbl = f"{show_count:02d} SHOW" + ("" if show_count == 1 else "S")

    return (
        f'<div class="{hdr_cls}">'
        f'<span class="hdr-left">'
        f'<span class="date-num">{esc(day_num)}</span>'
        f'<span class="date-stack">'
        f'<span class="date-mon-dow">{esc(mon_dow)}</span>'
        f"{note_html}"
        f"</span>"
        f"{kanji_html}"
        f"</span>"
        f'<span class="date-count">{esc(count_lbl)}</span>'
        f"</div>"
    )


def render_guide_rows(concerts_slice, venue_by_id, artists):
    groups = []
    group_map = {}
    for c in concerts_slice:
        d = str(c.get("date") or "")
        if d not in group_map:
            group_map[d] = []
            groups.append((d, group_map[d]))
        group_map[d].append(c)

    parts = []
    for d, items in groups:
        first_c = items[0]
        hol = is_holiday(first_c)
        hol_lbl = holiday_label(first_c)
        parts.append('<div class="date-group">')
        parts.append(render_guide_date_header(d, first_c.get("dow"), hol, hol_lbl, len(items)))
        parts.append('<div class="date-grid">')

        for c in items:
            v = venue_by_id.get(c.get("venue_id"), {})
            art = artist_for(artists, c.get("band")) or {}
            start = str(c.get("start") or "").strip()
            open_t = str(c.get("open") or "").strip()
            start_disp = "TBA" if (not start or start.lower() == "tba") else start
            open_html = (
                f'<span class="t-open">op {esc(open_t)}</span>'
                if open_t and open_t.lower() != "tba"
                else ""
            )

            is_event = art.get("kind") == "event"
            is_ov = is_overseas(c)
            overlay = ""
            if is_event:
                overlay += '<span class="sleeve-stamp sleeve-stamp-fest">FEST</span>'
            if is_ov:
                ov_cls = "sleeve-stamp sleeve-stamp-overseas sleeve-stamp-bottom" if is_event else "sleeve-stamp sleeve-stamp-overseas"
                overlay += f'<span class="{ov_cls}">OVERSEAS</span>'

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
            v_city = v.get("city") or v.get("prefecture") or "Japan"
            v_station = v.get("station") or ""
            notes = str(c.get("notes") or "").strip()
            price = str(c.get("price") or "").strip()
            status = str(c.get("status") or "").strip()
            is_sold_out = bool(c.get("sold_out") or "sold out" in status.lower())

            badges = []
            if c.get("fc_only"):
                badges.append('<span class="tag">FC Only</span>')
            if is_sold_out:
                badges.append('<span class="tag tag-soldout">Sold Out</span>')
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

            price_html = (
                f'<span class="g-price">{esc(price)}</span>'
                if price
                else '<span class="g-price is-tba">Price TBA</span>'
            )

            parts.append(
                '<div class="g-col">'
                '<article class="g-row">'
                '<div class="g-main">'
                + badge_html(artists, band, 56, overlay)
                + '<div class="g-body">'
                f'<div class="g-top"><span class="t-start">{esc(start_disp)}</span>{open_html}<span class="city-stamp">{esc(v_city.upper())}</span></div>'
                f'<div class="g-band">{esc(band)}{band_jp_html}</div>'
                f"{title_html}"
                f'<div class="g-venue"><strong>{esc(v_name)}</strong>'
                + (f' · <span class="g-station">{esc(v_station)}</span>' if v_station else "")
                + "</div>"
                + (f'<div class="g-notes">{esc(notes)}</div>' if notes else "")
                + (f'<div class="g-tags">{"".join(badges)}</div>' if badges else "")
                + "</div>"
                + "</div>"
                + '<div class="g-footer">'
                + price_html
                + links_html
                + "</div>"
                "</article>"
                "</div>"
            )

        parts.append("</div></div>")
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
                + (f'<div class="v-meta"><strong>Station:</strong> {esc(v.get("station"))}</div>' if v.get("station") else "")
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
            + badge_html(artists, t.get("band"), 48)
            + '<div class="tbd-body">'
            f'<div class="tbd-head">{esc(t.get("band"))}{esc(jp)}'
            + (f' — {esc(t.get("title"))}' if t.get("title") else "")
            + "</div>"
            + (f'<div class="tbd-win">{esc(win)}</div>' if win else "")
            + (f'<div class="tbd-notes">{esc(t.get("notes"))}</div>' if t.get("notes") else "")
            + (f'<div class="tbd-url"><a href="{esc(u)}" target="_blank" rel="noopener noreferrer">{esc(u)}</a></div>' if u else "")
            + "</div></article>"
        )

    seal_svg = emblem_svg.brand_seal_svg()

    guide_css = """
:root {
  --bg: #F2ECE1;
  --surface: #FBF9F5;
  --surface-alt: #E8E0D1;
  --hairline: #CEC5B6;
  --hairline-strong: #9C9180;
  --ink: #141312;
  --secondary: #4E4942;
  --muted: #6F695F;
  --accent: #C41E28;
  --accent-bg: #F9E6E7;
  --accent-ink: #A51720;
  --indigo: #223247;
  --indigo-bg: #E7ECF2;
  --font-sans: -apple-system, BlinkMacSystemFont, "Hiragino Kaku Gothic ProN", "Hiragino Sans", "Yu Gothic", sans-serif;
  --font-serif: "Hiragino Mincho ProN", "Yu Mincho", "MS PMincho", Georgia, serif;
}
*, *::before, *::after { box-sizing: border-box; }
body {
  margin: 0;
  background-color: var(--bg);
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='160' height='160'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.82' numOctaves='2' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='160' height='160' filter='url(%23n)' opacity='0.032'/%3E%3C/svg%3E");
  color: var(--ink);
  font-family: var(--font-sans);
  font-size: 13px;
  line-height: 1.42;
  font-variant-numeric: tabular-nums;
}
a { color: var(--accent-ink); text-decoration: none; }
a:hover { text-decoration: underline; }
.wrap { width: 100%; max-width: 1040px; margin: 0 auto; padding: 0 14px; }
.topbar { background-color: var(--bg); padding-top: 12px; }
.masthead-brand {
  display: -webkit-box;
  display: -ms-flexbox;
  display: flex;
  -webkit-box-align: center;
  -ms-flex-align: center;
  align-items: center;
}
.brand-seal {
  display: inline-block;
  width: 22px;
  height: 22px;
  margin-right: 8px;
  line-height: 0;
  -ms-flex-negative: 0;
  flex-shrink: 0;
}
.brand-seal svg { display: block; width: 22px; height: 22px; }
.top-title {
  font-family: var(--font-serif);
  font-size: 20px;
  font-weight: 700;
  letter-spacing: 0.04em;
  margin: 0;
  line-height: 1.2;
}
.brand-season {
  display: inline-block;
  font-family: var(--font-serif);
  font-size: 10px;
  font-weight: 700;
  color: var(--accent-ink);
  border: 1px solid var(--hairline-strong);
  border-radius: 2px;
  padding: 1px 5px;
  margin-left: 8px;
  line-height: 1.2;
}
.top-sub { font-size: 12px; color: var(--secondary); margin: 4px 0 8px; }
.top-nav { margin-bottom: 10px; }
.top-nav a {
  display: inline-block;
  font-size: 12px;
  font-weight: 700;
  padding: 3px 8px;
  margin-right: 6px;
  margin-bottom: 4px;
  border: 1px solid var(--hairline-strong);
  border-radius: 2px;
  background-color: var(--surface);
  color: var(--ink);
}
.double-rule {
  height: 4px;
  border-top: 2px solid var(--ink);
  border-bottom: 1px solid var(--hairline-strong);
}
h2 {
  font-family: var(--font-serif);
  font-size: 17px;
  font-weight: 700;
  letter-spacing: 0.04em;
  border-bottom: 2px solid var(--ink);
  padding-bottom: 5px;
  margin: 24px 0 12px;
}
.date-group { margin-bottom: 14px; }
.date-hdr {
  display: -webkit-box;
  display: -ms-flexbox;
  display: flex;
  -webkit-box-align: center;
  -ms-flex-align: center;
  align-items: center;
  -webkit-box-pack: justify;
  -ms-flex-pack: justify;
  justify-content: space-between;
  background-color: var(--surface-alt);
  border-top: 2px solid var(--ink);
  border-bottom: 1px solid var(--hairline-strong);
  padding: 6px 10px;
}
.date-hdr.is-holiday {
  background-color: var(--accent-bg);
  color: var(--accent-ink);
  border-top-color: var(--accent);
}
.hdr-left {
  display: -webkit-box;
  display: -ms-flexbox;
  display: flex;
  -webkit-box-align: center;
  -ms-flex-align: center;
  align-items: center;
}
.date-num {
  font-family: var(--font-serif);
  font-size: 36px;
  font-weight: 700;
  margin-right: 10px;
  line-height: 0.9;
}
.date-stack { display: block; }
.date-mon-dow {
  display: block;
  font-size: 11px;
  font-weight: 800;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}
.hdr-note {
  display: block;
  font-size: 10px;
  font-weight: 700;
  color: var(--accent-ink);
}
.date-kanji {
  display: inline-block;
  font-family: var(--font-serif);
  font-size: 12px;
  font-weight: 700;
  width: 22px;
  height: 22px;
  line-height: 20px;
  text-align: center;
  margin-left: 9px;
  border: 1px solid var(--ink);
  border-radius: 2px;
  background-color: var(--surface);
  color: var(--ink);
}
.date-kanji.is-holiday {
  background-color: var(--accent);
  border-color: var(--accent);
  color: #FFFFFF;
}
.date-count {
  font-size: 10px;
  font-weight: 800;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--secondary);
}
.date-grid {
  display: -webkit-box;
  display: -ms-flexbox;
  display: flex;
  -ms-flex-wrap: wrap;
  flex-wrap: wrap;
  margin: 8px -6px 0;
}
.g-col { width: 100%; padding: 0 6px 10px; display: -webkit-box; display: -ms-flexbox; display: flex; }
.g-row {
  width: 100%;
  display: -webkit-box;
  display: -ms-flexbox;
  display: flex;
  -webkit-box-orient: vertical;
  -webkit-box-direction: normal;
  -ms-flex-direction: column;
  flex-direction: column;
  -webkit-box-pack: justify;
  -ms-flex-pack: justify;
  justify-content: space-between;
  background-color: var(--surface);
  border: 1px solid var(--hairline);
  border-radius: 3px;
  overflow: hidden;
  page-break-inside: avoid;
  break-inside: avoid;
}
.g-main {
  display: -webkit-box;
  display: -ms-flexbox;
  display: flex;
  -webkit-box-align: start;
  -ms-flex-align: start;
  align-items: flex-start;
}
.artist-badge {
  position: relative;
  display: block;
  overflow: hidden;
  border: 1px solid var(--hairline);
  border-radius: 2px;
  background-color: var(--ink);
  margin: 8px 0 8px 8px;
  -ms-flex-negative: 0;
  flex-shrink: 0;
  line-height: 0;
}
.artist-thumb, .artist-crest { display: block; width: 100%; height: 100%; border: 0; -o-object-fit: cover; object-fit: cover; }
.sleeve-stamp {
  position: absolute;
  top: 2px;
  left: 2px;
  font-size: 7px;
  font-weight: 800;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  padding: 1px 3px;
  border-radius: 2px;
  line-height: 1.1;
}
.sleeve-stamp-fest { background-color: #141312; color: #FBF9F5; }
.sleeve-stamp-overseas { background-color: var(--accent); color: #FFFFFF; }
.sleeve-stamp-bottom { top: auto; bottom: 2px; }
.g-body { -webkit-box-flex: 1; -ms-flex: 1 1 auto; flex: 1 1 auto; min-width: 0; padding: 7px 9px; word-wrap: break-word; }
.g-top { margin-bottom: 2px; }
.t-start { font-size: 12px; font-weight: 800; margin-right: 5px; }
.t-open { font-size: 10px; color: var(--muted); margin-right: 6px; }
.city-stamp {
  display: inline-block;
  font-size: 9px;
  font-weight: 800;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  padding: 1px 4px;
  border: 1px solid var(--indigo);
  color: var(--indigo);
  background-color: var(--indigo-bg);
  border-radius: 2px;
  line-height: 1.15;
}
.g-band { font-size: 15px; font-weight: 800; line-height: 1.25; }
.band-jp { font-size: 11px; font-weight: 500; color: var(--muted); }
.g-title { font-size: 11px; color: var(--secondary); margin-top: 2px; }
.g-venue { font-size: 11px; margin-top: 3px; }
.g-station { color: var(--indigo); font-weight: 600; }
.g-notes { font-size: 11px; color: var(--secondary); margin-top: 3px; }
.g-tags { margin-top: 3px; }
.tag {
  display: inline-block;
  font-size: 9px;
  font-weight: 800;
  text-transform: uppercase;
  padding: 1px 5px;
  border: 1px solid var(--hairline-strong);
  border-radius: 2px;
  margin-right: 4px;
}
.tag-soldout { border-color: var(--accent); color: var(--accent-ink); text-decoration: line-through; }
.g-footer {
  display: -webkit-box;
  display: -ms-flexbox;
  display: flex;
  -ms-flex-wrap: wrap;
  flex-wrap: wrap;
  -webkit-box-align: center;
  -ms-flex-align: center;
  align-items: center;
  -webkit-box-pack: justify;
  -ms-flex-pack: justify;
  justify-content: space-between;
  padding: 5px 9px;
  border-top: 1px dashed var(--hairline-strong);
}
.g-price { font-size: 11px; font-weight: 700; color: var(--ink); margin-right: 8px; }
.g-price.is-tba { color: var(--muted); font-weight: 600; }
.g-links { margin-left: auto; }
.tkt-a {
  display: inline-block;
  font-size: 10px;
  font-weight: 700;
  padding: 2px 6px;
  margin-left: 4px;
  margin-bottom: 1px;
  border: 1px solid var(--ink);
  border-radius: 2px;
  background-color: transparent;
  color: var(--ink);
}
.tkt-a.is-accent { border-color: var(--accent); background-color: var(--accent); color: #FFFFFF; }
.tbd-item, .v-item {
  padding: 8px 6px;
  border-bottom: 1px solid var(--hairline);
  page-break-inside: avoid;
  break-inside: avoid;
}
.tbd-item {
  display: -webkit-box;
  display: -ms-flexbox;
  display: flex;
  -webkit-box-align: start;
  -ms-flex-align: start;
  align-items: flex-start;
  background-color: var(--surface);
  border: 1px solid var(--hairline);
  margin-bottom: 8px;
  border-radius: 3px;
}
.tbd-item .artist-badge { margin-right: 10px; }
.tbd-body { -webkit-box-flex: 1; -ms-flex: 1 1 auto; flex: 1 1 auto; min-width: 0; padding: 8px 10px 8px 0; }
.tbd-head, .v-name { font-size: 13px; font-weight: 800; }
.v-loc { font-weight: 500; color: var(--secondary); }
.tbd-win { font-size: 11px; font-weight: 700; color: var(--accent-ink); }
.tbd-notes, .v-meta { font-size: 11px; color: var(--secondary); }
.tbd-url, .v-links { font-size: 11px; margin-top: 2px; word-break: break-all; }
.reg-head {
  font-family: var(--font-serif);
  font-size: 14px;
  color: var(--accent-ink);
  margin: 16px 0 4px;
  border-bottom: 1px solid var(--hairline-strong);
  padding-bottom: 3px;
}
footer { margin: 24px 0 30px; font-size: 11px; color: var(--muted); border-top: 2px solid var(--ink); padding-top: 10px; }
@media (min-width: 760px) {
  .g-col { width: 50%; }
}
@media print {
  body { background-color: #FFFFFF; background-image: none; color: #000000; font-size: 9pt; }
  .no-print { display: none !important; }
  .wrap { max-width: none; padding: 0; }
  .date-hdr { background-color: #EFEFEF !important; color: #000000 !important; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  .date-hdr.is-holiday { border-top: 1.5pt solid #C41E28; color: #C41E28 !important; }
  a { color: #000000; text-decoration: underline; }
}
""".strip()

    guide_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>V-KEI ’27 · Pocket Shiori &amp; Printable Concert Guide (Zero-JS)</title>
  <meta name="description" content="Complete printable zero-JavaScript Japan Visual Kei pocket shiori (219 concerts) and venue station reference for March and April–May 2027.">
  <link rel="icon" type="image/svg+xml" href="{FAVICON_HREF}">
  <style>
{guide_css}
  </style>
</head>
<body>
  <header class="topbar">
    <div class="wrap">
      <div class="masthead-brand">
        <span class="brand-seal" aria-hidden="true">{seal_svg}</span>
        <h1 class="top-title">V-KEI ’27 · Pocket Shiori</h1>
        <span class="brand-season" aria-hidden="true">2027 春</span>
      </div>
      <p class="top-sub">{len(concerts)} confirmed concerts · {len(tbd_tours)} TBD tours · {len(real_venues)} mapped venues · All times JST · Zero-JS Zine</p>
      <nav class="top-nav no-print" aria-label="Guide sections">
        <a href="index.html">← Interactive App</a>
        <a href="#march">March ({len(march_concerts)})</a>
        <a href="#aprmay">Apr–May &amp; GW ({len(aprmay_concerts)})</a>
        <a href="#tbd">TBD Tours ({len(tbd_tours)})</a>
        <a href="#venues">Venue &amp; Station Reference ({len(real_venues)})</a>
      </nav>
    </div>
    <div class="double-rule" aria-hidden="true"></div>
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


def check_es5_js(js_text, label):
    errors = []
    stripped = re.sub(r"/\*[\s\S]*?\*/", "", js_text)
    stripped = re.sub(r"(?m)//.*$", "", stripped)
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
            errors.append(f"{label}: forbidden {desc} ({m.group(0)!r})")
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
    if len(venues) != 129:
        errors.append(f"Expected 129 venues, got {len(venues)}")
    if len(artists) != 116:
        errors.append(f"Expected 116 artists, got {len(artists)}")

    venue_by_id = {v["id"]: v for v in venues if v.get("id")}
    for c in concerts:
        vid = c.get("venue_id")
        if not vid or vid not in venue_by_id:
            errors.append(f"Concert {c.get('id')} has invalid venue_id: {vid!r}")
        tlinks = get_ticket_links(c)
        lbls = [lbl.lower() for lbl, _ in tlinks]
        if len(lbls) != len(set(lbls)):
            errors.append(f"Concert {c.get('id')} has duplicate ticket labels: {lbls}")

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
    emblems_js = read_text(os.path.join(SRC_DIR, "emblems.js"))
    app_js = read_text(os.path.join(SRC_DIR, "app.js"))
    tpl_html = read_text(os.path.join(SRC_DIR, "template.html"))

    for name, content in [
        ("src/template.html", tpl_html),
        ("src/styles.css", styles_css),
        ("src/emblems.js", emblems_js),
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
    if "VKEI_EMBLEMS" not in index_html:
        errors.append("index.html: missing embedded VKEI_EMBLEMS")

    errors.extend(check_css_ios12(styles_css, "src/styles.css"))
    m_guide_style = re.search(r"<style>([\s\S]*?)</style>", guide_html, re.IGNORECASE)
    if m_guide_style:
        errors.extend(check_css_ios12(m_guide_style.group(1), "guide.html <style>"))

    errors.extend(check_es5_js(emblems_js, "src/emblems.js"))
    errors.extend(check_es5_js(app_js, "src/app.js"))

    for js_file in ("emblems.js", "app.js"):
        proc = subprocess.run(
            ["node", "--check", os.path.join(SRC_DIR, js_file)],
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            errors.append(f"node --check src/{js_file} failed: {proc.stderr.strip()}")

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
            f"{len(venues)} venues, {len(artists)} artists, 0 <script> in guide.html, iOS-12 CSS & ES5 OK."
        )


if __name__ == "__main__":
    main()
