#!/usr/bin/env python3
"""Build data/artists.json + assets/artists/*.jpg for every act in the timetable.

Usage:
  python scripts/fetch_artist_art.py discover   # network: dump candidate matches -> scripts/_candidates.json
  python scripts/fetch_artist_art.py fetch      # network: download VERIFIED images (VERIFIED table below)
  python scripts/fetch_artist_art.py build      # offline: (re)write data/artists.json from images on disk

Images are only ever attached when listed in VERIFIED (a human-reviewed
band-key -> Deezer artist id / iTunes artwork url table) *and* the returned
artist name strictly matches the band's English or Japanese name.
Ambiguous or short names (BLAZE, 168, NEiN, Redo, ...) and multi-band bills
never get a photo automatically: they get a kamon/monogram crest instead.

Keyless APIs: Deezer artist search (images resized via CDN to 96x96 JPEG),
iTunes Search (JP storefront, artwork 100x100 JPEG).  No .webp ever.
"""
import json
import os
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(ROOT, "assets", "artists")
UA = {"User-Agent": "Mozilla/5.0 (vkei-japan-2027 artist-art fetcher)"}
SIZE = 96

# ---------------------------------------------------------------------------
# Verified matches (reviewed by hand from `discover` output).
#   key  -> ("deezer", artist_id, expected_name)  or  ("itunes", artwork_url_100, expected_name)
# Filled in after reviewing scripts/_candidates.json.
# ---------------------------------------------------------------------------
VERIFIED = {}
try:
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "verified_artists.json"), encoding="utf-8") as _f:
        VERIFIED = json.load(_f)
except (IOError, OSError, ValueError):
    VERIFIED = {}

# ---------------------------------------------------------------------------
# Crest palette / shape metadata
# ---------------------------------------------------------------------------
PALETTE = [  # (bg, fg, accent)  muted Japanese ink palette
    ("#1E1C1A", "#F4EFE6", "#B8292F"),  # sumi / vermilion
    ("#223042", "#EEF0F2", "#D9B26A"),  # indigo / gold
    ("#3D2332", "#F6ECEF", "#E0565B"),  # plum
    ("#28362B", "#EEF2EA", "#D8C27A"),  # moss
    ("#7C5828", "#FBF4E6", "#1E1C1A"),  # ochre
    ("#B8292F", "#FBF1EA", "#1E1C1A"),  # vermilion
]
SHAPES = ["diamond", "seal", "crest", "slash", "frame"]

# Short curated monograms (JP kanji/kana or mark) for acts with no usable JP name.
MONO_OVERRIDE = {
    "luna sea": "月", "mucc": "MU", "d=out": "ダ", "sadie": "サ", "kuroyume": "黒夢",
    "j (luna sea)": "J", "moi dix mois": "MD", "cali≠gari": "≠", "lm.c": "LM",
    "gotcharocka": "GR", "dir en grey": "DG", "vistlip": "vL", "lynch.": "ly",
    "plastic tree": "PT", "kiyoharu": "清", "golden bomber": "金爆",
    "kαin": "Kα", "d≒sire": "DS", "0.1g no gosan": "誤算", "168 (aoi)": "168",
}

EVENT_RE = re.compile(r"\s/\s|\s[×x]\s|/\s*$|^CRUSH OF MODE|Anniversary", re.I)


def norm(s):
    s = unicodedata.normalize("NFKC", s or "").lower()
    return re.sub(r"[^0-9a-z\u3040-\u30ff\u4e00-\u9fff]", "", s)


def strip_paren(s):
    return re.sub(r"\s*\(.*?\)\s*", " ", s or "").strip()


def is_event(band, ctype=None):
    b = band.strip()
    if EVENT_RE.search(b):
        return True
    if ctype in ("Festival", "Taiban"):
        return True
    return False


def load_bands():
    """Unique bands keyed by band.strip().lower() from data/*.json (or original index.html dump)."""
    rows = []
    for name in ("concerts.json", "tbd_tours.json"):
        p = os.path.join(DATA, name)
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, dict):
                d = d.get("concerts") or d.get("tbd_tours") or d.get("items") or []
            rows += d
    if not rows:
        p = os.path.join(ROOT, "scripts", "_orig_data.json")
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        rows = d["concerts"] + d["tbd_tours"]
    out = {}
    for r in rows:
        b = (r.get("band") or "").strip()
        if not b:
            continue
        k = b.lower()
        if k not in out:
            out[k] = {"band": b, "band_jp": (r.get("band_jp") or "").strip(), "type": r.get("type")}
    return out


def get_json(url, tries=3):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa
            last = e
            time.sleep(1.5 * (i + 1))
    print("  ! fetch failed:", url, last)
    return None


def get_bytes(url, tries=3):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.read()
        except Exception as e:  # noqa
            last = e
            time.sleep(1.5 * (i + 1))
    print("  ! download failed:", url, last)
    return None


def query_names(info):
    names = []
    for n in (strip_paren(info["band"]), strip_paren(info["band_jp"])):
        if n and n not in names:
            names.append(n)
    return names


def deezer_search(q):
    d = get_json("https://api.deezer.com/search/artist?limit=8&q=" + urllib.parse.quote(q))
    return (d or {}).get("data", [])


def itunes_search(q, entity):
    d = get_json("https://itunes.apple.com/search?country=jp&limit=8&entity=%s&term=%s" % (entity, urllib.parse.quote(q)))
    return (d or {}).get("results", [])


def deezer_img(url, size=SIZE):
    # Deezer CDN accepts arbitrary square sizes: .../250x250-000000-80-0-0.jpg
    return re.sub(r"/\d+x\d+-", "/%dx%d-" % (size, size), url)


def discover():
    bands = load_bands()
    cands = {}
    for k, info in bands.items():
        if is_event(info["band"]):
            continue
        names = query_names(info)
        want = set(norm(n) for n in names)
        entry = {"names": names, "deezer": [], "itunes": []}
        for q in names:
            for a in deezer_search(q):
                if norm(a.get("name")) in want:
                    entry["deezer"].append({"id": a["id"], "name": a["name"], "fans": a.get("nb_fan"),
                                            "pic": a.get("picture_medium"), "q": q})
            for a in itunes_search(q, "musicArtist"):
                if norm(a.get("artistName")) in want:
                    entry["itunes"].append({"id": a.get("artistId"), "name": a.get("artistName"),
                                            "genre": a.get("primaryGenreName"), "q": q})
            time.sleep(0.3)
        cands[k] = entry
        print("%-40s dz=%d it=%d" % (k[:40], len(entry["deezer"]), len(entry["itunes"])))
    with open(os.path.join(ROOT, "scripts", "_candidates.json"), "w", encoding="utf-8") as f:
        json.dump(cands, f, ensure_ascii=False, indent=1)


def slugify(key):
    s = unicodedata.normalize("NFKD", key)
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return s[:40] or "act"


def is_jpeg(b):
    return bool(b) and b[:2] == b"\xff\xd8"


def fetch():
    os.makedirs(OUT, exist_ok=True)
    bands = load_bands()
    ok = 0
    for k, v in VERIFIED.items():
        if k not in bands:
            print("skip (not in timetable):", k)
            continue
        slug = slugify(k)
        dest = os.path.join(OUT, slug + ".jpg")
        if os.path.exists(dest) and os.path.getsize(dest) > 0:
            ok += 1
            continue
        info = bands[k]
        want = set(norm(n) for n in query_names(info))
        img = None
        if v["src"] == "deezer":
            d = get_json("https://api.deezer.com/artist/%s" % v["id"])
            if not d or norm(d.get("name")) not in want:
                print("REJECT (name mismatch):", k, d and d.get("name"))
                continue
            url = d.get("picture_medium") or ""
            if "/images/artist/" not in url or "/images/artist//" in url:
                print("no picture:", k)
                continue
            img = get_bytes(deezer_img(url))
        elif v["src"] == "itunes":
            d = get_json("https://itunes.apple.com/lookup?country=jp&id=%s&entity=album&limit=5" % v["id"])
            res = [r for r in (d or {}).get("results", [])
                   if r.get("wrapperType") == "collection" and norm(r.get("artistName")) in want]
            if not res:
                print("REJECT (name mismatch):", k)
                continue
            url = res[0]["artworkUrl100"]
            img = get_bytes(url)
            time.sleep(0.5)
        if not is_jpeg(img):
            print("REJECT (not jpeg):", k)
            continue
        with open(dest, "wb") as f:
            f.write(img)
        ok += 1
        print("saved %-30s %5d B" % (slug, len(img)))
        time.sleep(0.2)
    print("images saved:", ok)


def initials(band):
    words = re.findall(r"[A-Za-z0-9]+", strip_paren(band))
    if not words:
        return "?"
    if len(words) == 1:
        w = words[0]
        return (w[:2]).upper() if len(w) > 1 else w.upper()
    return (words[0][0] + words[1][0]).upper()


def mono_for(key, info, event):
    if key in MONO_OVERRIDE:
        return MONO_OVERRIDE[key]
    jp = strip_paren(info["band_jp"])
    if event:
        first = re.split(r"\s[/×x]\s", info["band_jp"] or info["band"])[0]
        first = strip_paren(first)
        jp = first
    # first 1-2 CJK chars, when present
    m = re.findall(r"[\u3040-\u30ff\u4e00-\u9fff]", jp)
    if m and not event:
        return "".join(m[:2])
    if event and m:
        return m[0]
    return initials(info["band"])


def abbr_for(info):
    return initials(info["band"])


def build():
    bands = load_bands()
    out = {}
    used_slugs = set()
    i = 0
    for k, info in sorted(bands.items()):
        slug = slugify(k)
        n = 2
        base = slug
        while slug in used_slugs:
            slug = "%s-%d" % (base, n)
            n += 1
        used_slugs.add(slug)
        event = is_event(info["band"], info.get("type"))
        path = os.path.join(OUT, slug + ".jpg")
        has_img = False
        if os.path.exists(path):
            with open(path, "rb") as f:
                has_img = is_jpeg(f.read(2))
        # deterministic palette/shape from a stable hash of the key (not Python's salted hash())
        h = sum(ord(c) * (j + 1) for j, c in enumerate(k))
        bg, fg, accent = PALETTE[h % len(PALETTE)]
        shape = SHAPES[i % len(SHAPES)]
        i += 1
        if has_img:
            kind = "photo" if VERIFIED.get(k, {}).get("src") == "deezer" else "artwork"
        elif event:
            kind = "event"
        else:
            kind = "crest"
        out[k] = {
            "slug": slug,
            "image": ("assets/artists/%s.jpg" % slug) if has_img else None,
            "kind": kind,
            "mono": mono_for(k, info, event),
            "abbr": abbr_for(info),
            "shape": shape,
            "bg": bg,
            "fg": fg,
            "accent": accent,
        }
    with open(os.path.join(DATA, "artists.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1, sort_keys=True)
    kinds = {}
    for v in out.values():
        kinds[v["kind"]] = kinds.get(v["kind"], 0) + 1
    print("artists.json:", len(out), kinds)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "build"
    {"discover": discover, "fetch": fetch, "build": build}[cmd]()


if __name__ == "__main__":
    main()
