#!/usr/bin/env python3
"""Extract + reconcile VKEI '27 source data into canonical data/*.json.

Sources (frozen snapshots in data/_source/, taken from the original
index.html / guide.html before they were rebuilt from data/*.json):
  - data/_source/index_data.json     window.__VKEI_DATA__ (219 concerts, 4 TBD tours)
  - data/_source/guide_original.html original zero-JS guide (≈150 rows)
  - data/_source/venue_research.json optional {venue_id: {name_jp,address,area,...}}

If the snapshots are missing, they are (re)created from ./index.html and
./guide.html - ONLY valid while those files are still the originals
(pass --refresh to force re-extraction).

Outputs: data/venues.json, data/concerts.json, data/tbd_tours.json
Usage:   python scripts/extract_reconcile.py [--refresh]
"""
import json
import os
import re
import shutil
import sys
import datetime
from html.parser import HTMLParser
from collections import defaultdict, OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data')
SRC = os.path.join(DATA, '_source')
SNAP_INDEX = os.path.join(SRC, 'index_data.json')
SNAP_GUIDE = os.path.join(SRC, 'guide_original.html')
RESEARCH = os.path.join(SRC, 'venue_research.json')


# --------------------------------------------------------------------------
# 1. Source loading
# --------------------------------------------------------------------------
def ensure_snapshots(refresh=False):
    os.makedirs(SRC, exist_ok=True)
    if refresh or not os.path.exists(SNAP_INDEX):
        with open(os.path.join(ROOT, 'index.html'), encoding='utf-8') as f:
            html = f.read()
        m = re.search(r'/\*\s*VKEI_DATA_START\s*\*/\s*window\.__VKEI_DATA__\s*=\s*(.*?)\s*;\s*/\*\s*VKEI_DATA_END\s*\*/',
                      html, re.S)
        if not m:
            raise SystemExit('VKEI_DATA block not found in index.html')
        d = json.loads(m.group(1))
        if 'concerts' not in d or 'venue' not in d['concerts'][0]:
            raise SystemExit('index.html is no longer the original source; use data/_source snapshot')
        with open(SNAP_INDEX, 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
    if refresh or not os.path.exists(SNAP_GUIDE):
        shutil.copyfile(os.path.join(ROOT, 'guide.html'), SNAP_GUIDE)


class GuideParser(HTMLParser):
    def __init__(self):
        HTMLParser.__init__(self)
        self.in_tr = self.in_td = self.in_a = False
        self.href = None
        self.a_text, self.td_text = [], []
        self.row = None
        self.rows = []

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == 'tr':
            self.in_tr = True
            self.row = {'cells': [], 'links': []}
        elif tag == 'td' and self.in_tr:
            self.in_td = True
            self.td_text = []
        elif tag == 'a' and self.in_td:
            self.in_a = True
            self.href = d.get('href', '')
            self.a_text = []

    def handle_endtag(self, tag):
        if tag == 'a' and self.in_a:
            self.in_a = False
            self.row['links'].append({'text': ' '.join(''.join(self.a_text).split()), 'href': self.href})
        elif tag == 'td' and self.in_td:
            self.in_td = False
            self.row['cells'].append(' '.join(''.join(self.td_text).split()))
        elif tag == 'tr' and self.in_tr:
            self.in_tr = False
            if self.row['cells']:
                self.rows.append(self.row)

    def handle_data(self, data):
        if self.in_td:
            self.td_text.append(data)
        if self.in_a:
            self.a_text.append(data)


MONTHS = {'Mar': 3, 'Apr': 4, 'May': 5}


def parse_dates(s):
    """'Mar 11–13' / 'Apr 24 / May 2' / 'Apr 30 & May 1' -> ['2027-03-11', ...]"""
    out, month = [], None
    for part in re.split(r'\s*[/&]\s*', s.strip()):
        m = re.match(r'^(Mar|Apr|May)\s+(\d+)(?:[–-](\d+))?$', part)
        if m:
            month = MONTHS[m.group(1)]
            a, b = int(m.group(2)), int(m.group(3) or m.group(2))
        else:
            m = re.match(r'^(\d+)(?:[–-](\d+))?$', part)
            if not (m and month):
                continue
            a, b = int(m.group(1)), int(m.group(2) or m.group(1))
        for dd in range(a, b + 1):
            out.append('2027-%02d-%02d' % (month, dd))
    return out


# --------------------------------------------------------------------------
# 2. Venue canonicalisation
# --------------------------------------------------------------------------
def slugify(s):
    s = re.sub(r'\(.*?\)', ' ', s)                      # drop "(TOKYO)", "(Large Hall)", "(都内某所)"
    s = s.replace('&', ' ').replace('☆', '').replace('◇', '').replace('#', '')
    s = re.sub(r'[^A-Za-z0-9]+', '-', s).strip('-').lower()
    return s


# Station strings chosen where the source rows disagreed (all other venues keep
# their source string, with Stn -> Sta. normalisation).
STATION_FIX = {
    'Akabane ReNY alpha': 'JR Akabane Sta. East Exit (1 min)',
    'BLAZE GOTANDA': 'JR Gotanda Sta. East Exit (2 min) / Toei Gotanda Sta. A7 Exit',
    'EX THEATER ROPPONGI': 'Roppongi Sta. (5 min) / Nogizaka Sta. (8 min)',
    'Ikebukuro EDGE': 'JR Ikebukuro Sta. East Exit (2 min)',
    'Kashiwa PALOOZA': 'JR/Tobu Kashiwa Sta. East Exit (5 min)',
    'Koriyama CLUB #9': 'JR Koriyama Sta. West Exit (3 min)',
    'OSAKA RUIDO': 'Osaka Metro Shinsaibashi Sta. Exit 1 (5 min)',
    'SPiCE SAPPORO': 'Subway Nakajima-Koen Sta. Exit 2 (3 min) / Susukino Sta. (6 min)',
    'Sapporo PENNY LANE 24': 'Subway Kotoni Sta. Exit 3 (6 min)',
    'Shibuya REX': 'Shibuya Sta. West Exit (5 min) / Shinsen Sta. (5 min)',
    'Shibuya WWW X': 'JR Shibuya Sta. Hachiko Exit (7 min)',
    'Shibuya clubasia': 'Shinsen Sta. (5 min) / Shibuya Sta. (7 min)',
    'Shinsaibashi CLAPPER': 'Osaka Metro Shinsaibashi Sta. (5 min) / Nagahoribashi Sta. (4 min)',
    'Spotify O-Crest': 'Shinsen Sta. (5 min) / Shibuya Sta. (8 min)',
    'Spotify O-WEST': 'Shinsen Sta. (5 min) / Shibuya Sta. (8 min)',
    'Takadanobaba CLUB PHASE': 'JR/Metro Takadanobaba Sta. (5 min)',
}

# Verified / unified geo + station fixes (lat, lng, station, address ...).
# These win over the source rows AND over venue_research.json.
VENUE_FIX = {
    # --- explicit requirements -------------------------------------------
    'Yanagase ANTS': dict(lat=35.420078, lng=136.752904,
                          address='7-4 Yanagase-dori, Gifu-shi, Gifu B1F',
                          station='JR Gifu / Meitetsu Gifu Sta. (15 min walk)'),
    'Fukuoka INSA': dict(lat=33.589358, lng=130.408097,
                         address='3-5-7 Haruyoshi, Chuo-ku, Fukuoka B1F',
                         station='Tenjin-Minami / Kushida Shrine Sta. (8 min walk)'),
    'Zepp Nagoya': dict(lat=35.16336, lng=136.88474,
                        station='Sasashima-raibu Sta. (5 min) / Nagoya Sta. (12 min)'),
    'Zepp Haneda (TOKYO)': dict(lat=35.54739, lng=139.75654,
                                station='Tenkubashi Sta. (3 min walk)'),
    'Tokyo Venue TBA (都内某所)': dict(lat=None, lng=None, tba=True, station='TBA',
                                      address='TBA'),
    # --- unified conflicting pins (web-verified) -------------------------
    'Akabane ReNY alpha': dict(lat=35.778871, lng=139.722292,
                               address='Akabane Daiichi Hayama Bldg. B2F, 1-7-9 Akabane, Kita-ku, Tokyo'),
    'EX THEATER ROPPONGI': dict(lat=35.6611, lng=139.7273,
                                address='TV Asahi EX Tower, 1-2-9 Nishiazabu, Minato-ku, Tokyo'),
    'Koriyama CLUB #9': dict(lat=37.398937, lng=140.385693,
                             address='Dai-2 Masuko Bldg. B2F, 1-4-15 Omachi, Koriyama, Fukushima'),
    'Niigata CLUB RIVERST': dict(lat=37.9124, lng=139.0574),
    'OSAKA RUIDO': dict(lat=34.6768, lng=135.5013,
                        address='FPG links SHINSAIBASHI B1F, 3-10-11 Minamisenba, Chuo-ku, Osaka'),
    'SPiCE SAPPORO': dict(lat=43.0502, lng=141.3539),
    'Shibuya clubasia': dict(lat=35.659021, lng=139.695345,
                             address='1-8 Maruyamacho, Shibuya-ku, Tokyo'),
    'Shinsaibashi CLAPPER': dict(lat=34.6746, lng=135.5035),
    'Spotify O-WEST': dict(lat=35.658528, lng=139.695359,
                           address='2F, 2-3 Maruyamacho, Shibuya-ku, Tokyo'),
    'Spotify O-Crest': dict(lat=35.6579, lng=139.6952),
    'Takadanobaba CLUB PHASE': dict(lat=35.7147415, lng=139.7063351,
                                    address='Central Waseda B1F, 3-8-5 Takada, Toshima-ku, Tokyo'),
    'Yokohama ReNY beta': dict(lat=35.445714, lng=139.635031,
                               address='Kinoshita Shoji Bldg. 1F, 4-43 Masagocho, Naka-ku, Yokohama, Kanagawa'),
    # --- venues that had no station in the source -------------------------
    'Chiba LOOK': dict(station='Chiba Urban Monorail Sakaecho Sta. (1 min) / JR Chiba Sta. (6 min)',
                       address='1-6-2 Fujimi, Chuo-ku, Chiba'),
    'Fukuoka DRUM SON': dict(station='Subway Tenjin Sta. Exit 1 (8 min)',
                             address='Be-1 Bldg. 3F, 1-8-29 Maizuru, Chuo-ku, Fukuoka'),
    'Ikebukuro CHOP': dict(station='JR Ikebukuro Sta. North Exit (5 min)',
                           address='Sheema100 B1F, 2-46-3 Ikebukuro, Toshima-ku, Tokyo'),
    'Kagoshima SR HALL': dict(station='Kagoshima City Tram Takamibaba Stop (3 min) / Tenmonkan (5 min)',
                              address='Caparvo Bldg. 7F, 3-41 Higashisengokucho, Kagoshima'),
    'Kyoto MOJO': dict(station='Hankyu Karasuma Sta. / Subway Shijo Sta. Exit 24 (2 min)',
                       address='Shijo-Karasuma Onishi Bldg. B1F, 39-1 Tsukihokomachi, Shimogyo-ku, Kyoto'),
    'Sapporo Crazy Monkey': dict(station='Subway Hosui-Susukino Sta. (5 min) / Susukino Sta. (6 min)',
                                 address='Light Bldg. B1F, Minami 6-jo Nishi 4-chome, Chuo-ku, Sapporo'),
}

VENUE_KEEP_KEYS = ('name_jp', 'address', 'area')


def norm_station(s):
    s = re.sub(r'\bStn\b', 'Sta.', s or '')
    s = s.replace('Sta..', 'Sta.')
    return s.strip()


def build_venues(concerts, research):
    by_name = OrderedDict()
    for c in concerts:
        by_name.setdefault(c['venue'].strip(), []).append(c)

    venues, name_to_id, used = [], {}, set()
    for name in sorted(by_name, key=lambda s: s.lower()):
        cs = by_name[name]
        vid = slugify(name)
        assert vid and vid not in used, 'venue slug collision: %s' % vid
        used.add(vid)
        name_to_id[name] = vid
        c0 = cs[0]
        pref = c0['prefecture']
        ward_or_city = c0['city']
        city = 'Tokyo' if pref == 'Tokyo' else ward_or_city
        # most common station / coords across source rows
        station = STATION_FIX.get(name) or max(
            (s for s in set(c.get('station', '') for c in cs)),
            key=lambda s: ([c.get('station', '') for c in cs].count(s), len(s)))
        lat = next((c['lat'] for c in cs if c.get('lat') is not None), None)
        lng = next((c['lng'] for c in cs if c.get('lng') is not None), None)
        v = OrderedDict([
            ('id', vid), ('name', name.replace(' (都内某所)', '')),
            ('name_jp', ''), ('city', city), ('prefecture', pref), ('region', c0['region']),
            ('area', ward_or_city if pref == 'Tokyo' else ''),
            ('address', ''), ('station', norm_station(station)),
            ('lat', lat), ('lng', lng), ('tba', False),
        ])
        r = research.get(vid, {})
        for k in VENUE_KEEP_KEYS:
            if r.get(k):
                v[k] = r[k]
        fix = VENUE_FIX.get(name, {})
        for k, val in fix.items():
            v[k] = norm_station(val) if k == 'station' else val
        if not v['area']:
            v['area'] = v['city']
        if v.get('tba'):
            v['lat'] = v['lng'] = None
            v['name_jp'] = v['name_jp'] or '都内某所'
            v['area'] = 'TBA'
        venues.append(v)
    return venues, name_to_id


# --------------------------------------------------------------------------
# 3. Guide <-> index matching
# --------------------------------------------------------------------------
def gnorm(s):
    s = s.lower().replace('’', "'").replace('×', 'x').replace('☆', '').replace('◇', '').replace('≠', '')
    s = s.replace('ω', 'o').replace('λ', 'a').replace('α', 'a')
    s = s.replace('xaa-xaa', 'xaaxaa').replace('a-ko-chan', 'akochan')
    return re.sub(r'[^a-z0-9\u3040-\u30ff\u4e00-\u9fff]+', ' ', s).strip()


# normalised substrings which identify a venue inside a guide row
VEN_ALIAS = {
    'Spotify O-WEST': ['o west'], 'Spotify O-Crest': ['o crest'], 'Ikebukuro CHOP': ['chop'],
    'Ikebukuro EDGE': ['edge'], 'Shibuya clubasia': ['clubasia'], 'Takadanobaba CLUB PHASE': ['club phase'],
    'Hulic Hall Tokyo': ['hulic hall'], 'Veats Shibuya': ['veats'], 'Aoyama RizM': ['rizm'],
    'Akabane ReNY alpha': ['reny alpha'], 'Otsuka Hearts+': ['otsuka hearts'],
    'Zepp Haneda (TOKYO)': ['zepp haneda'], 'Toyosu PIT': ['toyosu pit'],
    'EX THEATER ROPPONGI': ['ex theater'], 'Shinjuku HEAD POWER': ['head power'],
    'Shinjuku LOFT': ['shinjuku loft'], 'BLAZE GOTANDA': ['blaze gotanda'],
    'Shibuya Kinmirai Kaikan': ['kinmiraikan'], 'Shibuya Ongakudo': ['ongakudo'],
    'Shibuya REX': ['shibuya rex'], 'SGC HALL ARIAKE': ['sgc hall'],
    'Zepp Shinjuku (TOKYO)': ['zepp shinjuku'], 'Shibuya WWW': ['shibuya www'],
    'Shibuya WWW X': ['www x'], 'shibuya eggman': ['eggman'], 'Shimokitazawa ReG': ['shimokitazawa reg'],
    'Higashi-Koenji Niman Denatsu': ['niman denatsu'], 'Shibuya Star Lounge': ['star lounge'],
    'Ebisu LIQUIDROOM': ['liquidroom'], 'Music Lab. Hamashobo': ['music lab hamashobo'],
    'Chiba LOOK': ['chiba look'], 'KT Zepp Yokohama': ['kt zepp'], 'Urawa Narciss': ['narciss'],
    'Yokohama ReNY beta': ['reny beta'],
    'Yokohama BAYSIS & Music Lab. Hamashobo': ['baysis and music lab'],
    'Mito LIGHT HOUSE': ['light house'], 'Tsukuba PARKDINER': ['parkdiner'],
    'Kashiwa PALOOZA': ['palooza'], "HEAVEN'S ROCK Saitama Shintoshin VJ-3": ['saitama shintoshin'],
    'F.A.D YOKOHAMA': ['f a d yokohama'], 'Yokohama BAYSIS': ['baysis'],
    'OSAKA MUSE': ['osaka muse'], 'Shinsaibashi CLAPPER': ['clapper'], 'Kyoto MOJO': ['kyoto mojo'],
    'KOBE BLUEPORT': ['blueport'], 'LIVE HOUSE Otoya AFTERBEAT': ['afterbeat'],
    'Osaka BananaHall': ['bananahall'], 'Shiga BARI-HARI': ['bari hari'], 'Osaka BIGCAT': ['bigcat'],
    'Wakayama LIVE SPACE MOMENTS': ['live space moments'],
    'Shinsaibashi Live House Pangea': ['pangea'], 'Ikoma RHEBGATE': ['rhebgate'],
    'Namba Hatch': ['namba hatch'], 'OSAKA RUIDO': ['osaka ruido'],
    'Shiga U☆STONE': ['u stone', 'ustone'], 'Sapporo PENNY LANE 24': ['penny lane 24'],
    'HOLIDAY NEXT NAGOYA': ['holiday next'], 'Zepp Nagoya': ['zepp nagoya'],
    'Nagoya ell.SIZE': ['ell size'], 'SPiCE SAPPORO': ['spice sapporo', 'spice'],
    'Sapporo Crazy Monkey': ['crazy monkey'], 'Nagoya SPADE BOX': ['spade box'],
    'Nagoya CLUB QUATTRO': ['nagoya club quattro'], 'Koriyama CLUB #9': ['club 9', 'sharp nine'],
    'Hiroshima Live STAR SIX ONE': ['star six one'], 'LIVE ROXY SHIZUOKA': ['live roxy'],
    'Nagoya ElectricLadyLand': ['electric lady land'], 'Sendai MACANA': ['macana'],
    'Niigata CLUB RIVERST': ['club riverst'], 'Fukuoka DRUM SON': ['drum son'],
    'Sendai Sunplaza Hall': ['sunplaza'], 'Kochi ri:ver': ['ri ver'],
    'Nagoya CLUB 3STAR IMAIKE': ['imaike 3star'], 'Kofu KAZOO HALL': ['kazoo hall'],
    'Zepp Sapporo': ['zepp sapporo'], 'Aichi Prefectural Art Theater Main Hall': ['aichi prefectural art'],
    'Fukuoka INSA': ['insa'], 'Yanagase ANTS': ['yanagase ants'], 'Sendai darwin': ['darwin'],
    'Fukuoka Sunpalace Hotel & Hall': ['sunpalace'], 'Kumamoto Django': ['django'],
    'Kanazawa gateBlack': ['gateblack'], 'Niigata LOTS': ['niigata lots'], 'CLUB CHAOS': ['club chaos'],
    'Nagoya RAD HALL': ['rad hall'], 'Kagoshima SR HALL': ['sr hall'],
    'Nagano CLUB JUNK BOX': ['club junk box'], 'Kashiwa Thumb Up': ['thumb up'],
    'SHIBUYA CLUB QUATTRO': ['shibuya club quattro'], 'HOLIDAY SHINJUKU': ['holiday shinjuku'],
    'Nippon Budokan': ['budokan'], 'Shinjuku ReNY': ['shinjuku reny'], 'Koenji HIGH': ['koenji high'],
    'Tokyo Kinema Club': ['kinema club'], 'GORILLA HALL OSAKA': ['gorilla hall'],
    'Fukuoka DRUM Be-1': ['drum be 1'], 'Sendai LIVE HOUSE enn 2nd': ['enn 2nd'],
    'Umeda Zeela': ['umeda zeela'], 'YCC Kenmin Bunka Hall (Large Hall)': ['ycc prefectural'],
    'Niterra Nippon Tokushu Togyo Civic Hall Forest Hall': ['niterra'], 'Oita AT HALL': ['at hall'],
    'Koriyama PEAK ACTION': ['peak action'], 'Sendai Rensa': ['rensa'],
    'Nagoya CLUB UPSET': ['club upset'], 'Shinsaibashi ANIMA': ['anima'], 'Festival Hall': ['festival hall'],
    'Asakusa Kagekijo': ['kagekijo'], 'Hoshigaoka ROCK BAR UK': ['rock bar uk'],
    'Ikebukuro BlackHole': ['blackhole', 'black hole'], 'Kawasaki Serbian Night': ['serbian night'],
    'Shinjuku club SCIENCE': ['club science'], 'Shin-Yokohama NEW SIDE BEACH!!': ['new side beach'],
    'Tokyo Venue TBA (都内某所)': ['venue tba'], 'Maebashi DYVER': ['dyver'],
    'Matsumoto ALECX': ['alecx'], 'Nishi-Ogikubo BETTY ROOM': ['betty room'],
    'Nishikawaguchi Hearts': ['nishikawaguchi hearts'], 'Otsuka Hearts+': ['otsuka hearts'],
    'Tower Records Shibuya': ['tower records'], 'Hitachi Systems Hall Sendai Theater Hall': ['hitachi systems'],
    'Okayama CRAZYMAMA 2nd Room': ['crazymama'], 'Takamatsu DIME': ['dime'],
    "Takamatsu sound space RIZIN'": ['rizin'], 'Acoustic Cabin Kakuredani': ['kakuredani'],
    'Kobe live music club PADOMA': ['padoma'], 'Nagoya MUSIC FARM': ['music farm'],
    'Motoyawata ROUTE14': ['route14'], 'Kanazawa AZ': ['kanazawa az'],
    'Shibuya Star Lounge': ['star lounge'], 'Zepp DiverCity (TOKYO)': ['zepp divercity'],
    'Nagoya CLUB UPSET': ['club upset'], 'Sendai LIVE HOUSE enn 2nd': ['enn 2nd'],
    'Sendai Rensa': ['rensa'], 'Sendai darwin': ['darwin'],
    'Fukuoka Sunpalace Hotel & Hall': ['sunpalace'],
}


def match_rows(concerts, rows):
    """Return {concert_index: [(row, link_list_for_concert), ...]} + unmatched rows."""
    by_date = defaultdict(list)
    for i, c in enumerate(concerts):
        by_date[c['date']].append(i)

    matched = defaultdict(list)
    unmatched_rows = []
    for row in rows:
        dates = parse_dates(row['cells'][0])
        text = ' ' + gnorm(' '.join(row['cells'])) + ' '
        hit_any = False
        for d in dates:
            cands = []
            for i in by_date.get(d, []):
                aliases = VEN_ALIAS.get(concerts[i]['venue'].strip(), [gnorm(concerts[i]['venue'])])
                if any((' %s ' % a) in text for a in aliases):
                    cands.append(i)
            if len(cands) > 1:   # disambiguate by band tokens
                def band_ok(i):
                    toks = [t for t in gnorm(concerts[i]['band'] + ' ' + concerts[i].get('band_jp', '')).split()
                            if len(t) >= 3]
                    return any((' %s ' % t) in text for t in toks)
                narrowed = [i for i in cands if band_ok(i)]
                cands = narrowed or cands
            for i in cands:
                matched[i].append((d, row))
                hit_any = True
        if not hit_any:
            unmatched_rows.append(row)
    return matched, unmatched_rows


# --------------------------------------------------------------------------
# 4. Links
# --------------------------------------------------------------------------
def is_home(url):
    m = re.match(r'^https?://[^/]+(/?)(\?.*)?$', url.strip())
    return bool(m)


def domain(url):
    m = re.match(r'^https?://([^/]+)', url.strip())
    return m.group(1).lower().replace('www.', '') if m else ''


VENDOR_DOMAINS = ('eplus.jp', 'eplus.tickets', 'livepocket.jp', 'tiget.net', 'l-tike.com', 'ticketdive.com',
                  't.pia.jp', 'pia.jp', 'lawson', 'ticket.rakuten', 'diskgarage.com', 'bitfan.id',
                  'starwave.official.ec', 'shop.mu-mo.net', 'zaiko.io')
LABELS = [
    ('eplus.tickets', 'e+ Overseas'), ('eplus.jp', 'e+'), ('livepocket.jp', 'LivePocket'), ('tiget.net', 'TIGET'),
    ('l-tike.com', 'Lawson Ticket'), ('ticketdive.com', 'TicketDive'), ('diskgarage.com', 'DISK GARAGE'),
    ('pia.jp', 'Pia'), ('bitfan.id', 'Bitfan'), ('starwave.official.ec', 'Official Shop'),
    ('shop.mu-mo.net', 'mu-mo'), ('zaiko.io', 'ZAIKO'), ('sundayfolk.com', 'Promoter'),
    ('kyodo-tohoku.com', 'Promoter'), ('fmniigata.com', 'Promoter'), ('visunavi.com', 'VISUNAVI'),
    ('gekirock.com', 'News'), ('vk.gy', 'News'), ('pbs.twimg.com', 'Poster'), ('x.com', 'X'),
    ('twitter.com', 'X'),
]


def link_label(url, text=''):
    d = domain(url)
    for key, label in LABELS:
        if d == key or d.endswith('.' + key) or d.endswith(key):
            if label == 'e+' and 'eplus.tickets' in d:
                return 'e+ Overseas'
            return label
    if 'overseas' in (text or '').lower():
        return 'Official (Overseas)'
    return 'Official'


def link_rank(url):
    d = domain(url)
    if re.search(r'\.(jpg|jpeg|png|gif)(\?|$)', url, re.I) or d in ('x.com', 'twitter.com'):
        return 0.5
    if is_home(url):
        return 3 if False else 1
    if any(v in d for v in VENDOR_DOMAINS):
        return 3
    return 2


def same_url(a, b):
    a, b = a.rstrip('/'), b.rstrip('/')
    return a == b or a.startswith(b) or b.startswith(a)


def pick_links(c, rows_for_concert):
    """Candidate [{label,url,text}] from guide rows for this concert."""
    out = []
    dlabel = None
    m = re.match(r'(\d{4})-(\d{2})-(\d{2})', c['date'])
    mon = {3: 'Mar', 4: 'Apr', 5: 'May'}[int(m.group(2))]
    dlabel = '%s %d' % (mon, int(m.group(3)))
    city = c['city']
    for d, row in rows_for_concert:
        links = row['links']
        if len(links) > 1:
            named = [l for l in links if dlabel.lower() in l['text'].lower()]
            if named:
                links = named
            else:
                links = [l for l in links if not re.match(r'^(Mar|Apr|May) \d+', l['text'])]
            citywords = ['Sendai', 'Osaka', 'Nagoya', 'Kofu', 'Sapporo', 'Fukuoka', 'Niigata', 'Koriyama']
            mine = [l for l in links if city in l['text'] or c['city'] in l['text']]
            if mine:
                links = mine
            else:
                others = [l for l in links if any(w in l['text'] for w in citywords)]
                links = [l for l in links if l not in others] or links
        for l in links:
            out.append({'url': l['href'], 'text': l['text']})
    return out


# --------------------------------------------------------------------------
# 5. Guide price / time parsing
# --------------------------------------------------------------------------
def guide_price(row):
    cell = row['cells'][-1]
    for sent in re.split(r'(?<=[.])\s+', cell):
        if '¥' in sent and 'general sale' not in sent.lower().split('¥')[0]:
            s = sent.strip().rstrip('.')
            s = re.sub(r'\s*plus drink', ' (+1D)', s)
            s = re.sub(r'\s+plus drink and tax', ' (+1D)', s)
            return s
    return ''


def guide_start(row, c):
    """Single unambiguous HH:MM for the concert, else ''."""
    cell = ' '.join(row['cells'][1:3])
    times = re.findall(r'\b(\d{1,2}:\d{2})\b', cell)
    return times[0].zfill(5) if len(set(times)) == 1 else ''


def slug_band(b):
    s = re.sub(r'[^a-z0-9]+', '-', b.lower()).strip('-')
    return s[:16].strip('-') or 'event'


# --------------------------------------------------------------------------
# 6. Official verified fixes
# --------------------------------------------------------------------------
def apply_official_fixes(cons):
    for c in cons:
        if c['band'] == 'Kuroyume' and c['venue_id'] == 'zepp-nagoya':
            if c['date'] == '2027-03-05':
                c.update(open='18:00', start='19:00')
            elif c['date'] == '2027-03-06':
                c.update(open='16:00', start='17:00')
            c['price'] = '1F ¥14,000 / 2F ¥15,000 (+1D)'
            c['notes'] = c['notes'].replace(' (times TBA)', '')
        if c['band'] == 'Kuroyume' and c['venue_id'] == 'zepp-haneda':
            c['price'] = '1F ¥14,000 / 2F ¥15,000 (+1D)'
        if c['band'].startswith('Redo') and c['date'] == '2027-03-07' and c['venue_id'] == 'music-lab-hamashobo':
            c.update(open='17:30', start='18:00', price='Adv ¥5,500 / VIP ¥9,000 / Door ¥6,000 (+1D)')
            c['notes'] = (c['notes'].rstrip() + ' VIP event: open 15:00 / start 15:30 (VIP ticket holders).').strip()
        if c['band'] == 'DAMNED' and c['date'] == '2027-03-30' and c['venue_id'] == 'ebisu-liquidroom':
            c.update(open='18:00', start='18:30', price='Adv ¥4,500 (+1D)', overseas=True)
            existing = [l for l in c['ticket_links'] if 'liquidroom.net' in l['url']]
            liq = None
            for l in existing:
                if not is_home(l['url']) or liq is None:
                    liq = l
            if liq is None:
                liq = {'label': 'LIQUIDROOM', 'url': 'https://www.liquidroom.net/schedule/damned_20270330'}
            liq = {'label': 'LIQUIDROOM', 'url': liq['url']}
            ov = {'label': 'e+ Overseas', 'url': 'https://eplus.tickets/damned/'}
            c['ticket_links'] = [ov, liq]
            c['ticket_url'], c['ticket_label'] = ov['url'], ov['label']


# --------------------------------------------------------------------------
# 7. Main
# --------------------------------------------------------------------------
def main():
    refresh = '--refresh' in sys.argv
    ensure_snapshots(refresh)
    with open(SNAP_INDEX, encoding='utf-8') as f:
        src = json.load(f)
    with open(SNAP_GUIDE, encoding='utf-8') as f:
        gp = GuideParser()
        gp.feed(f.read())
    rows = gp.rows
    research = {}
    if os.path.exists(RESEARCH):
        with open(RESEARCH, encoding='utf-8') as f:
            research = json.load(f)

    sc = src['concerts']
    assert len(sc) == 219 and len(src['tbd_tours']) == 4
    venues, name_to_id = build_venues(sc, research)
    matched, unmatched_rows = match_rows(sc, rows)

    cons = []
    conflicts = []
    n_deep_added = 0
    for i, s in enumerate(sc):
        vid = name_to_id[s['venue'].strip()]
        dow = datetime.date.fromisoformat(s['date']).strftime('%a')
        assert dow == s['weekday'], (s['date'], dow, s['weekday'])
        grows = matched.get(i, [])
        cand = pick_links(s, grows)

        # ---- links ----
        idx_url = (s.get('source_url') or '').strip()
        links = []            # [{label,url,rank}]

        def add(url, label=None, text=''):
            if not url:
                return
            for l in links:
                if same_url(l['url'], url):
                    if link_rank(url) > l['rank'] or (len(url) > len(l['url']) and link_rank(url) == l['rank']
                                                      and l['src'] == 'guide'):
                        l['url'] = url
                    return
            links.append({'label': label or link_label(url, text), 'url': url, 'rank': link_rank(url),
                          'src': 'x'})

        idx_label = link_label(idx_url, '') if idx_url else ''
        if idx_url:
            links.append({'label': idx_label, 'url': idx_url, 'rank': link_rank(idx_url), 'src': 'index'})
        for l in cand:
            u = l['url']
            rk = link_rank(u)
            lbl = link_label(u, l['text'])
            merged = False
            for ex in links:
                if same_url(ex['url'], u):
                    # Upgrade homepage -> deep link, or higher-rank link, or longer session-specific URL of same rank
                    if rk > ex['rank'] or (rk == ex['rank'] and len(u) > len(ex['url'])):
                        ex['url'] = u
                        ex['rank'] = rk
                        ex['label'] = lbl
                        ex['src'] = 'guide'
                    merged = True
                    break
            if not merged:
                links.append({'label': lbl, 'url': u, 'rank': rk, 'src': 'guide'})
        # primary = best rank, ties -> earliest (index first)
        ordered = sorted(enumerate(links), key=lambda t: (-t[1]['rank'], t[0]))
        links = [l for _, l in ordered]
        prim = links[0]
        # drop generic vendor homepages (e.g. https://eplus.jp/) and bare homepage when a deeper link exists
        final = []
        for l in links:
            if is_home(l['url']) and any(v in domain(l['url']) for v in VENDOR_DOMAINS):
                continue
            if l['rank'] <= 0.5 and l is prim and len(links) > 1:
                continue
            final.append(l)
        if not final:
            final = [prim]
        if final[0]['rank'] >= 2 and s.get('source_url') and is_home(s['source_url']):
            n_deep_added += 1
        # keep an "Official" homepage link only if distinct domain from primary (max 3 links)
        ticket_links = []
        seen = set()
        for l in final:
            if l['url'] in seen:
                continue
            seen.add(l['url'])
            ticket_links.append({'label': l['label'], 'url': l['url']})
        ticket_links = ticket_links[:3]
        if is_home(ticket_links[0]['url']):
            ticket_links[0]['label'] = ticket_links[0]['label'] if ticket_links[0]['label'] != 'Official' else 'Official'

        # ---- times / price ----
        open_t, start_t, price = s.get('open_time', ''), s.get('start_time', ''), s.get('price', '')
        if not start_t and grows:
            gs = guide_start(grows[0][1], s)
            if gs and len(grows) == 1 and len(parse_dates(grows[0][1]['cells'][0])) == 1:
                start_t = gs
        if start_t and grows:
            gs = guide_start(grows[0][1], s)
            if gs and gs != start_t and len(parse_dates(grows[0][1]['cells'][0])) == 1:
                conflicts.append((s['date'], s['band'], 'start', start_t, gs))
        if not price and grows:
            gp_ = guide_price(grows[0][1])
            if gp_:
                price = gp_

        guide_text = ' '.join(' '.join(r['cells']) for _, r in grows).lower()
        sold_out = 'sold out' in (s.get('notes', '') + ' ' + guide_text).lower()
        overseas = (any('eplus.tickets' in l['url'] for l in ticket_links)
                    or 'overseas' in s.get('notes', '').lower()
                    or any('overseas' in (l['text'] or '').lower() for _, r in grows for l in r['links']))
        gw = '2027-04-29' <= s['date'] <= '2027-05-05'
        status = 'sold_out' if sold_out else ('fc_only' if s.get('fc_only') else ('confirmed' if start_t else 'tba'))

        cons.append(OrderedDict([
            ('id', ''), ('date', s['date']), ('dow', dow), ('band', s['band']), ('band_jp', s.get('band_jp', '')),
            ('title', s.get('event', '')), ('venue_id', vid), ('open', open_t), ('start', start_t),
            ('price', price), ('ticket_url', ticket_links[0]['url']), ('ticket_label', ticket_links[0]['label']),
            ('ticket_links', ticket_links), ('overseas', bool(overseas)), ('status', status), ('is_gw', gw),
            ('event_type', s.get('type', '')), ('notes', s.get('notes', '')),
            ('fc_only', bool(s.get('fc_only'))), ('sold_out', sold_out),
            ('source_label', s.get('source_label', '')), ('url_verified', bool(s.get('url_verified'))),
        ]))

    apply_official_fixes(cons)
    for c in cons:   # status after fixes
        c['status'] = ('sold_out' if c['sold_out'] else 'fc_only' if c['fc_only']
                       else 'confirmed' if c['start'] else 'tba')

    cons.sort(key=lambda c: (c['date'], c['start'] or '99:99', c['band']))
    used = set()
    for c in cons:
        base = '%s-%s' % (c['date'][5:].replace('-', ''), slug_band(c['band']))
        cid = base
        if cid in used:
            cid = '%s-%s' % (base, c['venue_id'][:12].strip('-'))
        n = 2
        while cid in used:
            cid = '%s-%s-%d' % (base, c['venue_id'][:12].strip('-'), n)
            n += 1
        used.add(cid)
        c['id'] = cid

    # ---- TBD tours ----
    cities = {
        'D=OUT': ['Nationwide (47 prefectures)'],
        'MERRY': ['Tokyo', 'Nagoya', 'Osaka'],
        'OSAKA MUSE 40th Anniversary Special DAY1': ['Tokyo (SGC HALL ARIAKE)'],
        'SCISSOR': ['TBD'],
    }
    tbd = []
    tused = set()
    for t in src['tbd_tours']:
        tid = re.sub(r'[^a-z0-9]+', '-', t['band'].lower()).strip('-')[:24].strip('-')
        assert tid not in tused
        tused.add(tid)
        tbd.append(OrderedDict([
            ('id', tid), ('band', t['band']), ('band_jp', t.get('band_jp', '')), ('title', t['title']),
            ('window', t['window']), ('cities', cities.get(t['band'], [])), ('notes', t.get('notes', '')),
            ('url', t.get('source_url', '')), ('source_label', t.get('source_label', '')),
        ]))

    os.makedirs(DATA, exist_ok=True)
    for name, obj in (('venues.json', venues), ('concerts.json', cons), ('tbd_tours.json', tbd)):
        with open(os.path.join(DATA, name), 'w', encoding='utf-8', newline='\n') as f:
            json.dump(obj, f, ensure_ascii=False, indent=1)
            f.write('\n')

    print('venues=%d (real=%d) concerts=%d tbd=%d' % (len(venues), sum(1 for v in venues if not v['tba']),
                                                        len(cons), len(tbd)))
    print('guide rows=%d, unmatched rows=%d, concerts matched=%d' % (len(rows), len(unmatched_rows), len(matched)))
    for r in unmatched_rows:
        print('  UNMATCHED ROW:', r['cells'][:3])
    print('primary link upgraded from homepage to deep link: %d' % n_deep_added)
    for cf in conflicts:
        print('  TIME CONFLICT (kept index):', cf)


if __name__ == '__main__':
    main()
