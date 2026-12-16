(function () {
  'use strict';

  var DATA = window.__VKEI_DATA__ || { venues: [], concerts: [], tbd_tours: [] };
  var VENUES = isArray(DATA.venues) ? DATA.venues : [];
  var CONCERTS = isArray(DATA.concerts) ? DATA.concerts : [];
  var TBD_TOURS = isArray(DATA.tbd_tours) ? DATA.tbd_tours : [];
  var ARTISTS = (DATA.artists && typeof DATA.artists === 'object') ? DATA.artists : {};

  var INITIAL_LIMIT = 60;
  var STORAGE_SAVED = 'vkei27_saved';
  var STORAGE_THEME = 'vkei27_theme';

  var LEAFLET_CSS = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.css';
  var LEAFLET_JS = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.js';
  var OSM_URL = 'https://tile.openstreetmap.org/{z}/{x}/{y}.png';
  var OSM_ATTR = '&copy; OpenStreetMap contributors';
  var GSI_URL = 'https://cyberjapandata.gsi.go.jp/xyz/pale/{z}/{x}/{y}.png';
  var GSI_ATTR = '&copy; Geospatial Information Authority of Japan (GSI)';

  var MONTHS_SHORT = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'];

  var DOW_KANJI = {
    mon: '月',
    tue: '火',
    wed: '水',
    thu: '木',
    fri: '金',
    sat: '土',
    sun: '日'
  };

  var HOLIDAYS_2027 = {
    '2027-03-21': 'Vernal Equinox',
    '2027-03-22': 'Equinox Observed',
    '2027-04-29': 'Showa Day · GW',
    '2027-04-30': 'Golden Week',
    '2027-05-01': 'Golden Week',
    '2027-05-02': 'Golden Week',
    '2027-05-03': 'Constitution Day · GW',
    '2027-05-04': 'Greenery Day · GW',
    '2027-05-05': 'Children’s Day · GW'
  };

  var SPRING_HIGHLIGHTS = [
    {
      title: 'KUROYUME Zepp Tour',
      band: 'Kuroyume',
      query: 'Kuroyume',
      dateLabel: 'MAR 05–13',
      cityLabel: 'Nagoya · Tokyo'
    },
    {
      title: 'SONOSEKAI 2027',
      band: 'Arlequin / Plastic Tree / lynch. / DEZERT / Royz / Amai Bouryoku',
      query: 'SONOSEKAI',
      dateLabel: 'MAR 13',
      cityLabel: 'EX THEATER · Tokyo'
    },
    {
      title: 'OSAKA MUSE 40th',
      band: "SHAZNA / PENICILLIN / Plastic Tree / FANTASTIC◇CIRCUS / wyse / D'espairsRay",
      query: 'OSAKA MUSE 40th',
      dateLabel: 'MAR 21–22',
      cityLabel: 'SGC Ariake · Tokyo'
    },
    {
      title: 'DAMNED LIQUIDROOM',
      band: 'DAMNED',
      query: 'DAMNED',
      dateLabel: 'MAR 30',
      cityLabel: 'LIQUIDROOM · Tokyo'
    }
  ];

  var CITY_BOUNDS = {
    Tokyo: [35.6812, 139.735, 12],
    Osaka: [34.675, 135.502, 13],
    Nagoya: [35.168, 136.906, 13],
    Yokohama: [35.447, 139.638, 13],
    Sendai: [38.260, 140.872, 13],
    Fukuoka: [33.590, 130.399, 13],
    Sapporo: [43.062, 141.350, 13]
  };

  var VENUE_HOSTS = {
    'hamashobo.com': true,
    'liquidroom.net': true,
    'ruido.org': true,
    'yokohamabaysis.com': true,
    'black-hole.jp': true,
    'gorillahall.jp': true
  };

  var PROMOTER_HOSTS = {
    'sundayfolk.com': true,
    'kyodo-tohoku.com': true,
    'fmniigata.com': true
  };

  var memStorage = {};
  var venueById = {};
  var concertById = {};
  var i;

  for (i = 0; i < VENUES.length; i++) {
    if (VENUES[i] && VENUES[i].id) {
      venueById[VENUES[i].id] = VENUES[i];
    }
  }
  for (i = 0; i < CONCERTS.length; i++) {
    if (CONCERTS[i] && CONCERTS[i].id) {
      concertById[CONCERTS[i].id] = CONCERTS[i];
    }
  }

  var state = {
    view: 'shows',
    layoutMode: 'gallery',
    dateTab: 'all',
    q: '',
    region: '',
    city: '',
    ticket: '',
    type: '',
    venue: '',
    showAll: false,
    filtersOpen: false,
    savedIds: [],
    expandedNotes: {},
    mapCity: 'all',
    tileSource: 'osm',
    selectedVenueId: ''
  };

  // DOM references
  var elBrandSeal = document.getElementById('brand-seal');
  var elTabShows = document.getElementById('tab-shows');
  var elTabMap = document.getElementById('tab-map');
  var elBrandHome = document.getElementById('brand-home');
  var elBtnTheme = document.getElementById('btn-theme');
  var elViewShows = document.getElementById('view-shows');
  var elViewMap = document.getElementById('view-map');
  var elSavedCount = document.getElementById('saved-count');
  var elSearchInput = document.getElementById('search-input');
  var elBtnModeGallery = document.getElementById('btn-mode-gallery');
  var elBtnModeList = document.getElementById('btn-mode-list');
  var elBtnFilters = document.getElementById('btn-filters');
  var elFilterBadge = document.getElementById('filter-badge');
  var elFiltersDrawer = document.getElementById('filters-drawer');
  var elFilterRegion = document.getElementById('filter-region');
  var elFilterCity = document.getElementById('filter-city');
  var elFilterTicket = document.getElementById('filter-ticket');
  var elFilterType = document.getElementById('filter-type');
  var elBtnClearFilters = document.getElementById('btn-clear-filters');
  var elSavedBar = document.getElementById('saved-bar');
  var elSavedBarText = document.getElementById('saved-bar-text');
  var elBtnCopyShare = document.getElementById('btn-copy-share');
  var elBtnClearSaved = document.getElementById('btn-clear-saved');
  var elHighlightsStrip = document.getElementById('highlights-strip');
  var elResultsSummary = document.getElementById('results-summary');
  var elVenueChip = document.getElementById('venue-chip');
  var elVenueChipText = document.getElementById('venue-chip-text');
  var elVenueChipClear = document.getElementById('venue-chip-clear');
  var elScheduleList = document.getElementById('schedule-list');
  var elTbdList = document.getElementById('tbd-list');
  var elCityPills = document.getElementById('city-pills');
  var elMapCount = document.getElementById('map-count');
  var elBtnTileSource = document.getElementById('btn-tile-source');
  var elMapLayout = document.getElementById('map-layout');
  var elMapCanvas = document.getElementById('map-canvas');
  var elMapFallback = document.getElementById('map-fallback');
  var elVenueSheet = document.getElementById('venue-sheet');
  var elSheetName = document.getElementById('sheet-name');
  var elSheetSub = document.getElementById('sheet-sub');
  var elSheetMeta = document.getElementById('sheet-meta');
  var elSheetActions = document.getElementById('sheet-actions');
  var elSheetShows = document.getElementById('sheet-shows');
  var elBtnCloseSheet = document.getElementById('btn-close-sheet');
  var elToast = document.getElementById('toast');

  // Map runtime state
  var leafletStatus = 'idle'; // idle | loading | ready | error
  var leafletCallbacks = [];
  var mapInstance = null;
  var tileLayer = null;
  var markerLayer = null;
  var markersByVenueId = {};
  var tileErrorCount = 0;
  var toastTimer = null;
  var searchTimer = null;

  // ES5 Utility Helpers
  function isArray(v) {
    return Object.prototype.toString.call(v) === '[object Array]';
  }

  function trimStr(s) {
    return String(s || '').replace(/^\s+|\s+$/g, '');
  }

  function lowerStr(s) {
    return String(s || '').toLowerCase();
  }

  function pad2(n) {
    return n < 10 ? '0' + String(n) : String(n);
  }

  function escHtml(s) {
    return String(s || '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function safeUrl(url) {
    var u = trimStr(url);
    if (!u) return '';
    if (u.indexOf('https://') === 0 || u.indexOf('http://') === 0) {
      return u;
    }
    return '';
  }

  function hasClass(el, cls) {
    if (!el) return false;
    return (' ' + el.className + ' ').indexOf(' ' + cls + ' ') !== -1;
  }

  function addClass(el, cls) {
    if (!el || hasClass(el, cls)) return;
    el.className = trimStr(el.className + ' ' + cls);
  }

  function removeClass(el, cls) {
    if (!el) return;
    var cur = ' ' + el.className + ' ';
    while (cur.indexOf(' ' + cls + ' ') !== -1) {
      cur = cur.replace(' ' + cls + ' ', ' ');
    }
    el.className = trimStr(cur);
  }

  function closestAttr(el, attrName) {
    while (el && el !== document) {
      if (el.getAttribute && el.getAttribute(attrName) !== null) {
        return el;
      }
      el = el.parentNode;
    }
    return null;
  }

  function storageGet(key) {
    try {
      if (window.localStorage) {
        return window.localStorage.getItem(key);
      }
    } catch (e) {}
    return memStorage.hasOwnProperty(key) ? memStorage[key] : null;
  }

  function storageSet(key, val) {
    memStorage[key] = String(val);
    try {
      if (window.localStorage) {
        window.localStorage.setItem(key, String(val));
      }
    } catch (e) {}
  }

  function showToast(msg) {
    if (!elToast) return;
    elToast.textContent = msg;
    elToast.hidden = false;
    if (toastTimer) {
      clearTimeout(toastTimer);
    }
    toastTimer = setTimeout(function () {
      elToast.hidden = true;
    }, 2400);
  }

  // Artist badges & full-bleed risograph concert posters (via VKEI_EMBLEMS)
  var FALLBACK_PALETTE = [
    ['#1A1918', '#F5F2EB', '#C41E28'],
    ['#223247', '#F5F2EB', '#D9A441'],
    ['#442329', '#F5F2EB', '#E83B42'],
    ['#29342B', '#F5F2EB', '#C9B36B'],
    ['#6B4C26', '#FBF6EA', '#1A1918'],
    ['#C41E28', '#FBF6EA', '#1A1918']
  ];
  var FALLBACK_SHAPES = ['eclipse', 'rings', 'diamond', 'hanko', 'slash', 'crescent', 'ripple', 'grid', 'sunburst', 'tanzaku'];

  function artistFor(band) {
    var key = trimStr(band).toLowerCase();
    return ARTISTS.hasOwnProperty(key) ? ARTISTS[key] : null;
  }

  function hashStr(s) {
    var h = 0;
    for (var n = 0; n < s.length; n++) {
      h = (h * 31 + s.charCodeAt(n)) % 2147483647;
    }
    return h;
  }

  function autoAbbr(band) {
    var words = trimStr(band).replace(/[^A-Za-z0-9\u3040-\u30ff\u4e00-\u9fff ]/g, ' ').split(/\s+/);
    var out = '';
    for (var n = 0; n < words.length && out.length < 2; n++) {
      if (words[n]) out += words[n].charAt(0).toUpperCase();
    }
    if (out.length === 1 && words[0] && words[0].length > 1) {
      out += words[0].charAt(1).toLowerCase();
    }
    return out || '?';
  }

  function fallbackArtObj(band) {
    var h = hashStr(trimStr(band).toLowerCase());
    var pal = FALLBACK_PALETTE[h % FALLBACK_PALETTE.length];
    var ab = autoAbbr(band);
    return {
      mono: ab,
      abbr: ab,
      shape: FALLBACK_SHAPES[h % FALLBACK_SHAPES.length],
      bg: pal[0],
      fg: pal[1],
      accent: pal[2]
    };
  }

  function crestSvg(band, size) {
    var art = artistFor(band) || fallbackArtObj(band);
    if (window.VKEI_EMBLEMS && window.VKEI_EMBLEMS.renderCrestSvg) {
      return window.VKEI_EMBLEMS.renderCrestSvg(art, size);
    }
    var lbl = escHtml(art.mono || art.abbr || '?');
    return '<svg class="artist-crest" xmlns="http://www.w3.org/2000/svg" width="' + size + '" height="' + size + '" viewBox="0 0 64 64" aria-hidden="true">' +
      '<rect width="64" height="64" fill="' + escHtml(art.bg || '#141312') + '"/>' +
      '<text x="32" y="39" text-anchor="middle" font-size="20" font-weight="700" fill="' + escHtml(art.fg || '#FBF9F5') + '">' + lbl + '</text></svg>';
  }

  function artistBadgeHtml(band, size, containerCls, overlayHtml) {
    var art = artistFor(band);
    var inner;
    var img = art && art.image ? String(art.image) : '';
    if (img && img.indexOf('assets/artists/') === 0) {
      inner = '<img class="artist-thumb" src="' + escHtml(img) + '" width="' + size + '" height="' + size + '" loading="lazy" alt="">';
    } else {
      inner = crestSvg(band, size);
    }
    return '<span class="' + containerCls + '">' +
      '<span class="artist-slot" data-badge-band="' + escHtml(band) + '" data-badge-size="' + size + '">' + inner + '</span>' +
      (overlayHtml || '') +
      '</span>';
  }

  // Broken <img> never shows: swap in VKEI_EMBLEMS.renderCrestSvg (error events do not bubble, so capture)
  function onBadgeImgError(e) {
    var t = e.target;
    if (!t || lowerStr(t.tagName) !== 'img' || !hasClass(t, 'artist-thumb')) return;
    var slot = t.parentNode;
    if (!slot || !slot.getAttribute) return;
    var band = slot.getAttribute('data-badge-band') || '';
    var size = parseInt(slot.getAttribute('data-badge-size'), 10) || 96;
    var art = artistFor(band) || fallbackArtObj(band);
    if (window.VKEI_EMBLEMS && window.VKEI_EMBLEMS.renderCrestSvg) {
      slot.innerHTML = window.VKEI_EMBLEMS.renderCrestSvg(art, size);
    } else {
      slot.innerHTML = crestSvg(band, size);
    }
  }

  // Theme management
  function isDarkMode() {
    return hasClass(document.documentElement, 'dark');
  }

  function syncThemeUi() {
    var dark = isDarkMode();
    if (elBtnTheme) {
      elBtnTheme.textContent = dark ? 'Light' : 'Dark';
    }
    var metaTheme = document.querySelector ? document.querySelector('meta[name="theme-color"]') : null;
    if (metaTheme) {
      metaTheme.setAttribute('content', dark ? '#0D0C0B' : '#F2ECE1');
    }
  }

  function toggleTheme() {
    if (isDarkMode()) {
      removeClass(document.documentElement, 'dark');
      storageSet(STORAGE_THEME, 'light');
    } else {
      addClass(document.documentElement, 'dark');
      storageSet(STORAGE_THEME, 'dark');
    }
    syncThemeUi();
    if (mapInstance) {
      renderMapMarkers(true);
    }
  }

  // Layout mode switcher (Gallery vs List)
  function syncLayoutModeUi() {
    var isList = state.layoutMode === 'list';
    if (elBtnModeGallery) {
      if (isList) {
        removeClass(elBtnModeGallery, 'is-active');
        elBtnModeGallery.setAttribute('aria-pressed', 'false');
      } else {
        addClass(elBtnModeGallery, 'is-active');
        elBtnModeGallery.setAttribute('aria-pressed', 'true');
      }
    }
    if (elBtnModeList) {
      if (isList) {
        addClass(elBtnModeList, 'is-active');
        elBtnModeList.setAttribute('aria-pressed', 'true');
      } else {
        removeClass(elBtnModeList, 'is-active');
        elBtnModeList.setAttribute('aria-pressed', 'false');
      }
    }
    if (elScheduleList) {
      if (isList) {
        addClass(elScheduleList, 'is-list-mode');
      } else {
        removeClass(elScheduleList, 'is-list-mode');
      }
    }
  }

  // Saved itinerary & URL parsing (no URLSearchParams)
  function parseSavedFromUrl() {
    var sources = [window.location.hash || '', window.location.search || ''];
    var found = [];
    var s, i, j, raw, parts, kv, decoded, items, id;

    for (s = 0; s < sources.length; s++) {
      raw = sources[s];
      if (!raw) continue;
      if (raw.charAt(0) === '#' || raw.charAt(0) === '?') {
        raw = raw.slice(1);
      }
      parts = raw.split('&');
      for (i = 0; i < parts.length; i++) {
        kv = parts[i].split('=');
        if (kv[0] === 'saved' && kv[1]) {
          try {
            decoded = decodeURIComponent(kv[1]);
          } catch (e) {
            decoded = kv[1];
          }
          items = decoded.split(',');
          for (j = 0; j < items.length; j++) {
            id = trimStr(items[j]);
            if (id && concertById.hasOwnProperty(id) && found.indexOf(id) === -1) {
              found.push(id);
            }
          }
        }
      }
    }
    return found;
  }

  function loadSavedIds() {
    var list = [];
    var raw = storageGet(STORAGE_SAVED);
    var parsed, k, id;
    if (raw) {
      try {
        parsed = JSON.parse(raw);
        if (isArray(parsed)) {
          for (k = 0; k < parsed.length; k++) {
            id = String(parsed[k] || '');
            if (id && concertById.hasOwnProperty(id) && list.indexOf(id) === -1) {
              list.push(id);
            }
          }
        }
      } catch (e) {}
    }

    var urlIds = parseSavedFromUrl();
    if (urlIds.length > 0) {
      for (k = 0; k < urlIds.length; k++) {
        if (list.indexOf(urlIds[k]) === -1) {
          list.push(urlIds[k]);
        }
      }
      state.dateTab = 'saved';
      storageSet(STORAGE_SAVED, JSON.stringify(list));
      showToast('Loaded ' + urlIds.length + ' shared show' + (urlIds.length === 1 ? '' : 's'));
    }

    state.savedIds = list;
  }

  function persistSavedIds() {
    storageSet(STORAGE_SAVED, JSON.stringify(state.savedIds));
    updateSavedCountUi();
  }

  function isConcertSaved(id) {
    return state.savedIds.indexOf(id) !== -1;
  }

  function toggleSavedConcert(id) {
    if (!id) return;
    var idx = state.savedIds.indexOf(id);
    if (idx === -1) {
      state.savedIds.push(id);
    } else {
      state.savedIds.splice(idx, 1);
    }
    persistSavedIds();
    renderSchedule();
    if (state.selectedVenueId) {
      renderVenueSheet(state.selectedVenueId);
    }
  }

  function updateSavedCountUi() {
    var count = state.savedIds.length;
    if (elSavedCount) {
      elSavedCount.textContent = String(count);
    }
    if (elSavedBarText) {
      elSavedBarText.textContent = count + ' saved show' + (count === 1 ? '' : 's');
    }
  }

  function buildShareUrl() {
    var base = window.location.href.split('#')[0].split('?')[0];
    var encoded = [];
    for (var k = 0; k < state.savedIds.length; k++) {
      encoded.push(encodeURIComponent(state.savedIds[k]));
    }
    return base + '#saved=' + encoded.join(',');
  }

  function copyShareLink() {
    if (state.savedIds.length === 0) {
      showToast('Star some shows first to share');
      return;
    }
    var url = buildShareUrl();
    try {
      window.location.hash = 'saved=' + state.savedIds.join(',');
    } catch (e) {}

    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(url).then(
        function () { showToast('Share link copied'); },
        function () { fallbackCopyText(url); }
      );
    } else {
      fallbackCopyText(url);
    }
  }

  function fallbackCopyText(text) {
    var ta = document.createElement('textarea');
    ta.value = text;
    ta.setAttribute('readonly', '');
    ta.style.position = 'fixed';
    ta.style.top = '-9999px';
    ta.style.left = '-9999px';
    document.body.appendChild(ta);
    ta.focus();
    ta.select();
    try {
      ta.setSelectionRange(0, text.length);
    } catch (e) {}
    var ok = false;
    try {
      ok = document.execCommand('copy');
    } catch (e) {
      ok = false;
    }
    document.body.removeChild(ta);
    showToast(ok ? 'Share link copied' : 'URL updated in address bar');
  }

  // Venue, Ticket Label Classification & Data Helpers
  function getVenue(venueId) {
    return venueById.hasOwnProperty(venueId) ? venueById[venueId] : null;
  }

  function venueHasCoords(v) {
    return !!(v && !v.tba && typeof v.lat === 'number' && typeof v.lng === 'number' && !isNaN(v.lat) && !isNaN(v.lng));
  }

  function extractHost(url) {
    var u = lowerStr(url).replace(/^https?:\/\//, '');
    var slash = u.indexOf('/');
    var q = u.indexOf('?');
    var end = u.length;
    if (slash !== -1 && slash < end) end = slash;
    if (q !== -1 && q < end) end = q;
    var host = u.slice(0, end);
    if (host.indexOf('www.') === 0) {
      host = host.slice(4);
    }
    return host;
  }

  function extractPath(url) {
    var u = lowerStr(url).replace(/^https?:\/\//, '');
    var slash = u.indexOf('/');
    return slash === -1 ? '/' : u.slice(slash);
  }

  function endsWithStr(str, suffix) {
    if (str.length < suffix.length) return false;
    return str.indexOf(suffix, str.length - suffix.length) !== -1;
  }

  function classifyTicketLabel(rawLabel, url) {
    var host = extractHost(url);
    var path = extractPath(url);
    var raw = trimStr(rawLabel);

    if (host === 'eplus.tickets' || endsWithStr(host, '.eplus.tickets')) return 'e+ Overseas';
    if (host === 'eplus.jp' || endsWithStr(host, '.eplus.jp')) return 'e+';
    if (host === 'livepocket.jp' || endsWithStr(host, '.livepocket.jp')) return 'LivePocket';
    if (host === 'tiget.net' || endsWithStr(host, '.tiget.net')) return 'TIGET';
    if (host === 'pia.jp' || endsWithStr(host, '.pia.jp')) return 'Pia';
    if (host === 'l-tike.com' || endsWithStr(host, '.l-tike.com')) return 'Lawson';
    if (host === 'bitfan.id' || endsWithStr(host, '.bitfan.id')) return 'Bitfan';
    if (host === 'diskgarage.com' || endsWithStr(host, '.diskgarage.com')) return 'Disk Garage';
    if (host === 'ticketdive.com' || endsWithStr(host, '.ticketdive.com')) return 'TicketDive';
    if (host === 'shop.mu-mo.net') return 'mu-mo';
    if (host === 'visunavi.com' || endsWithStr(host, '.visunavi.com')) return 'VISUNAVI';
    if (host === 'vk.gy') return 'vk.gy';
    if (PROMOTER_HOSTS.hasOwnProperty(host)) return 'Promoter';
    if (VENUE_HOSTS.hasOwnProperty(host)) return 'Venue';
    if (host === 'x.com' || host === 'twitter.com') return 'X';
    if (host === 'pbs.twimg.com') return 'Poster';

    if (!raw || lowerStr(raw) === 'official' || lowerStr(raw) === 'tickets') {
      if (path.indexOf('/liveschedule') !== -1 || path.indexOf('/schedule') !== -1 || path.indexOf('/live') === 0) {
        return 'Schedule';
      }
      if (path.indexOf('/news') !== -1 || path.indexOf('/post-') !== -1) {
        return 'Info';
      }
      return raw || 'Official';
    }
    return raw;
  }

  function isOverseasConcert(c) {
    if (!c) return false;
    if (c.overseas) return true;
    var url = lowerStr(c.ticket_url);
    var lbl = lowerStr(c.ticket_label);
    if (url.indexOf('eplus.tickets') !== -1 || lbl.indexOf('overseas') !== -1) {
      return true;
    }
    if (isArray(c.ticket_links)) {
      for (var k = 0; k < c.ticket_links.length; k++) {
        var lk = c.ticket_links[k];
        if (lk && (lowerStr(lk.url).indexOf('eplus.tickets') !== -1 || lowerStr(lk.label).indexOf('overseas') !== -1)) {
          return true;
        }
      }
    }
    return false;
  }

  function getTicketLinks(c) {
    var rawList = [];
    var seenUrls = {};
    var k, lk, u;
    if (isArray(c.ticket_links)) {
      for (k = 0; k < c.ticket_links.length; k++) {
        lk = c.ticket_links[k];
        u = safeUrl(lk && lk.url);
        if (u && !seenUrls[u]) {
          seenUrls[u] = true;
          rawList.push({ rawLabel: lk.label || '', url: u });
        }
      }
    }
    u = safeUrl(c.ticket_url);
    if (u && !seenUrls[u]) {
      seenUrls[u] = true;
      rawList.push({ rawLabel: c.ticket_label || '', url: u });
    }

    var out = [];
    var usedLabels = {};
    for (k = 0; k < rawList.length; k++) {
      var item = rawList[k];
      var lbl = classifyTicketLabel(item.rawLabel, item.url);
      var key = lowerStr(lbl);
      if (usedLabels[key]) {
        var path = extractPath(item.url);
        var host = extractHost(item.url);
        var alt = '';
        if ((path.indexOf('schedule') !== -1 || path.indexOf('/live') !== -1) && !usedLabels['schedule']) {
          alt = 'Schedule';
        } else if ((path.indexOf('/news') !== -1 || path.indexOf('/post-') !== -1) && !usedLabels['info']) {
          alt = 'Info';
        } else if (lbl !== 'Venue' && (path === '/' || path === '') && !usedLabels['official']) {
          alt = 'Official';
        } else if (host && !usedLabels[lowerStr(host)]) {
          alt = host;
        } else {
          var n = 2;
          while (usedLabels[lowerStr(lbl + ' (' + n + ')')]) {
            n += 1;
          }
          alt = lbl + ' (' + n + ')';
        }
        lbl = alt;
        key = lowerStr(lbl);
      }
      usedLabels[key] = true;
      out.push({ label: lbl, url: item.url });
    }
    return out;
  }

  function isFcOrPending(c) {
    if (c.fc_only) return true;
    var st = lowerStr(c.status);
    var pr = lowerStr(c.price);
    var nt = lowerStr(c.notes);
    return (
      st.indexOf('fc') !== -1 ||
      st.indexOf('fan') !== -1 ||
      st.indexOf('lottery') !== -1 ||
      st.indexOf('tba') !== -1 ||
      st.indexOf('pending') !== -1 ||
      pr.indexOf('fc') !== -1 ||
      nt.indexOf('fan-club') !== -1 ||
      nt.indexOf('fc-only') !== -1 ||
      nt.indexOf('fc only') !== -1
    );
  }

  function formatDateHeading(dateStr, dow) {
    var parts = String(dateStr || '').split('-');
    if (parts.length !== 3) return String(dateStr || '');
    var mIdx = parseInt(parts[1], 10) - 1;
    var mon = (mIdx >= 0 && mIdx < 12) ? MONTHS_SHORT[mIdx] : parts[1];
    var day = parts[2];
    var d = dow ? String(dow).toUpperCase() : '';
    return mon + ' ' + day + (d ? ' · ' + d : '');
  }

  function getDowKanji(dow) {
    var k = lowerStr(trimStr(dow));
    return DOW_KANJI.hasOwnProperty(k) ? DOW_KANJI[k] : '';
  }

  function isGoldenWeek(c) {
    if (c.is_gw) return true;
    return c.date >= '2027-04-29' && c.date <= '2027-05-05';
  }

  function isHolidayDate(dateStr, dow, isGw) {
    if (isGw) return true;
    if (lowerStr(dow) === 'sun') return true;
    return HOLIDAYS_2027.hasOwnProperty(dateStr);
  }

  function getHolidayLabel(dateStr, dow, isGw) {
    if (HOLIDAYS_2027.hasOwnProperty(dateStr)) {
      return HOLIDAYS_2027[dateStr];
    }
    if (isGw) return 'Golden Week';
    if (lowerStr(dow) === 'sun') return 'Sunday';
    return '';
  }

  // Populate Filter Selects
  function populateFilterOptions() {
    var regions = {};
    var cities = {};
    var types = {};
    var k, v, c;

    for (k = 0; k < CONCERTS.length; k++) {
      c = CONCERTS[k];
      v = getVenue(c.venue_id);
      if (v) {
        if (v.region) regions[v.region] = true;
        if (v.city && (!state.region || v.region === state.region)) {
          cities[v.city] = (cities[v.city] || 0) + 1;
        }
      }
      if (c.event_type) {
        types[c.event_type] = true;
      }
    }

    var regionList = Object.keys(regions).sort();
    fillSelect(elFilterRegion, 'All regions', regionList, state.region);

    var cityList = Object.keys(cities).sort();
    fillSelect(elFilterCity, 'All cities', cityList, state.city);

    var typeList = Object.keys(types).sort();
    fillSelect(elFilterType, 'All formats', typeList, state.type);
  }

  function fillSelect(selectEl, defaultLabel, items, currentVal) {
    if (!selectEl) return;
    var html = '<option value="">' + escHtml(defaultLabel) + '</option>';
    var stillValid = false;
    for (var k = 0; k < items.length; k++) {
      var val = items[k];
      if (val === currentVal) stillValid = true;
      html += '<option value="' + escHtml(val) + '"' + (val === currentVal ? ' selected' : '') + '>' + escHtml(val) + '</option>';
    }
    selectEl.innerHTML = html;
    if (!stillValid && currentVal) {
      selectEl.value = '';
    }
  }

  // Filtering
  function hasActiveFilters() {
    return !!(
      trimStr(state.q) ||
      state.region ||
      state.city ||
      state.ticket ||
      state.type ||
      state.venue
    );
  }

  function filterConcerts() {
    var q = lowerStr(trimStr(state.q));
    var out = [];
    var k, c, v, links, hay;

    for (k = 0; k < CONCERTS.length; k++) {
      c = CONCERTS[k];
      v = getVenue(c.venue_id);

      if (state.dateTab === 'mar') {
        if (String(c.date || '').indexOf('2027-03-') !== 0) continue;
      } else if (state.dateTab === 'aprmay') {
        if (String(c.date || '') < '2027-04-01') continue;
      } else if (state.dateTab === 'gw') {
        if (!isGoldenWeek(c)) continue;
      } else if (state.dateTab === 'saved') {
        if (!isConcertSaved(c.id)) continue;
      }

      if (state.venue && c.venue_id !== state.venue) continue;
      if (state.region && (!v || v.region !== state.region)) continue;
      if (state.city && (!v || v.city !== state.city)) continue;
      if (state.type && c.event_type !== state.type) continue;

      if (state.ticket === 'overseas') {
        if (!isOverseasConcert(c)) continue;
      } else if (state.ticket === 'direct') {
        links = getTicketLinks(c);
        if (links.length === 0) continue;
      } else if (state.ticket === 'public') {
        if (isFcOrPending(c)) continue;
      } else if (state.ticket === 'fc') {
        if (!isFcOrPending(c)) continue;
      }

      if (q) {
        hay = lowerStr(
          [
            c.date,
            c.band,
            c.band_jp,
            c.title,
            c.notes,
            c.price,
            v ? v.name : '',
            v ? v.name_jp : '',
            v ? v.city : '',
            v ? v.prefecture : '',
            v ? v.area : '',
            v ? v.station : ''
          ].join(' ')
        );
        if (hay.indexOf(q) === -1) continue;
      }

      out.push(c);
    }

    return out;
  }

  // Featured Spring Highlights Strip (desktop >= 760px when viewing All & unfiltered)
  function renderHighlightsStrip() {
    if (!elHighlightsStrip) return;
    if (state.dateTab !== 'all' || hasActiveFilters()) {
      elHighlightsStrip.hidden = true;
      elHighlightsStrip.innerHTML = '';
      return;
    }

    var html = '<div class="highlights-head">Featured Spring Highlights</div><div class="highlights-grid">';
    for (var k = 0; k < SPRING_HIGHLIGHTS.length; k++) {
      var item = SPRING_HIGHLIGHTS[k];
      html +=
        '<div class="highlight-col">' +
          '<button type="button" class="highlight-card" data-highlight-query="' + escHtml(item.query) + '">' +
            artistBadgeHtml(item.band, 66, 'highlight-thumb', '') +
            '<span class="highlight-meta">' +
              '<span class="highlight-title">' + escHtml(item.title) + '</span>' +
              '<span class="highlight-date">' + escHtml(item.dateLabel) + '</span>' +
              '<span class="highlight-city">' + escHtml(item.cityLabel) + '</span>' +
            '</span>' +
          '</button>' +
        '</div>';
    }
    html += '</div>';
    elHighlightsStrip.innerHTML = html;
    elHighlightsStrip.hidden = false;
  }

  // Rendering Ticket-Stub Cards
  function renderTicketLinksHtml(c, clsName) {
    var links = getTicketLinks(c);
    if (links.length === 0) return '';
    var html = '<div class="' + (clsName || 'ticket-links') + '">';
    for (var k = 0; k < links.length; k++) {
      var lk = links[k];
      var isOv = lowerStr(lk.url).indexOf('eplus.tickets') !== -1 || lowerStr(lk.label).indexOf('overseas') !== -1;
      html += '<a class="tkt-link' + (isOv ? ' is-overseas' : '') + '" href="' + escHtml(lk.url) + '" target="_blank" rel="noopener noreferrer">' + escHtml(lk.label) + '</a>';
    }
    html += '</div>';
    return html;
  }

  function renderConcertCard(c) {
    var v = getVenue(c.venue_id);
    var art = artistFor(c.band);
    var saved = isConcertSaved(c.id);
    var canMap = venueHasCoords(v);
    var startStr = trimStr(c.start);
    var openStr = trimStr(c.open);
    var isTbaTime = !startStr || lowerStr(startStr) === 'tba';
    var timeLabel = isTbaTime ? 'TBA' : startStr;

    var isEvent = !!(art && art.kind === 'event');
    var isOv = isOverseasConcert(c);
    var stampHtml = '';
    if (isEvent) {
      stampHtml += '<span class="sleeve-stamp sleeve-stamp-fest">FEST</span>';
    }
    if (isOv) {
      stampHtml += '<span class="sleeve-stamp sleeve-stamp-overseas' + (isEvent ? ' sleeve-stamp-bottom' : '') + '">OVERSEAS</span>';
    }

    var cityRaw = v ? (v.city || v.prefecture || '') : '';
    var cityUpper = cityRaw ? cityRaw.toUpperCase() : 'JAPAN';
    var cityStampHtml = '<span class="city-stamp">' + escHtml(cityUpper) + '</span>';

    var bandJp = (c.band_jp && c.band_jp !== c.band) ? '<span class="ticket-band-jp">' + escHtml(c.band_jp) + '</span>' : '';
    var titleHtml = c.title ? '<div class="ticket-title" title="' + escHtml(c.title) + '">' + escHtml(c.title) + '</div>' : '';

    var venueName = v ? v.name : 'Venue TBA';
    var stationStr = (v && v.station) ? v.station : '';
    var venueLineHtml =
      '<div class="ticket-venue-row" title="' + escHtml(venueName + (stationStr ? ' · ' + stationStr : '')) + '">' +
        '<span class="ticket-venue-name">' + escHtml(venueName) + '</span>' +
        (stationStr ? ' · <span class="ticket-station">' + escHtml(stationStr) + '</span>' : '') +
      '</div>';

    var notesText = trimStr(c.notes);
    var isExpanded = !!(notesText && state.expandedNotes[c.id]);
    var stLower = lowerStr(c.status);
    var isSoldOut = !!(c.sold_out || stLower.indexOf('sold out') !== -1);
    var isFcOnly = !!c.fc_only;
    var showStatusTag = !!(c.status && stLower !== 'confirmed' && stLower !== 'on sale' && stLower !== 'available' && !isSoldOut);

    var detailsHtml = '';
    if (notesText || isSoldOut || isFcOnly || showStatusTag) {
      detailsHtml += '<div class="ticket-details-row">';
      if (notesText) {
        detailsHtml += '<button type="button" class="details-btn' + (isExpanded ? ' is-open' : '') + '" data-toggle-details="' + escHtml(c.id) + '" aria-expanded="' + (isExpanded ? 'true' : 'false') + '">' + (isExpanded ? 'Details −' : 'Details +') + '</button>';
      }
      if (isFcOnly) {
        detailsHtml += '<span class="gig-tag">FC Only</span>';
      }
      if (isSoldOut) {
        detailsHtml += '<span class="gig-tag gig-tag-soldout">Sold Out</span>';
      } else if (showStatusTag) {
        detailsHtml += '<span class="gig-tag">' + escHtml(c.status) + '</span>';
      }
      detailsHtml += '</div>';
      if (notesText) {
        detailsHtml += '<div class="ticket-notes"' + (isExpanded ? '' : ' hidden') + '>' + escHtml(notesText) + '</div>';
      }
    }

    var mapBtnHtml = canMap
      ? '<button type="button" class="map-row-btn" data-map-venue="' + escHtml(v.id) + '" aria-label="Show ' + escHtml(v.name) + ' on map">Map</button>'
      : '';

    var priceText = trimStr(c.price);
    var priceHtml = priceText
      ? '<span class="ticket-price">' + escHtml(priceText) + '</span>'
      : '<span class="ticket-price is-tba">Price TBA</span>';

    return (
      '<div class="card-col">' +
        '<article class="ticket-card' + (saved ? ' is-saved' : '') + '">' +
          '<div class="ticket-main">' +
            artistBadgeHtml(c.band, 96, 'ticket-sleeve', stampHtml) +
            '<div class="ticket-body">' +
              '<div class="ticket-top">' +
                '<div class="ticket-top-left">' +
                  '<span class="ticket-time' + (isTbaTime ? ' is-tba' : '') + '">' + escHtml(timeLabel) + '</span>' +
                  (openStr && lowerStr(openStr) !== 'tba' ? '<span class="ticket-open">op ' + escHtml(openStr) + '</span>' : '') +
                  cityStampHtml +
                '</div>' +
                '<div class="ticket-top-actions">' +
                  mapBtnHtml +
                  '<button type="button" class="save-btn' + (saved ? ' is-saved' : '') + '" data-save-id="' + escHtml(c.id) + '" aria-pressed="' + (saved ? 'true' : 'false') + '" aria-label="Save concert">' + (saved ? '★' : '☆') + '</button>' +
                '</div>' +
              '</div>' +
              '<div class="ticket-band-row"><span class="ticket-band">' + escHtml(c.band) + '</span>' + bandJp + '</div>' +
              titleHtml +
              venueLineHtml +
              detailsHtml +
            '</div>' +
          '</div>' +
          '<div class="ticket-footer">' +
            priceHtml +
            renderTicketLinksHtml(c, 'ticket-links') +
          '</div>' +
        '</article>' +
      '</div>'
    );
  }

  function buildDateBannerHtml(dateStr, dow, isHol, holLabel, showCount) {
    var parts = String(dateStr || '').split('-');
    var yearStr = parts.length === 3 ? parts[0] : '2027';
    var dayNum = parts.length === 3 ? parts[2] : dateStr;
    var mIdx = parts.length === 3 ? (parseInt(parts[1], 10) - 1) : -1;
    var mon = (mIdx >= 0 && mIdx < 12) ? MONTHS_SHORT[mIdx] : '';
    var dUpper = dow ? String(dow).toUpperCase() : '';
    var monYearDow = mon + ' ' + yearStr + (dUpper ? ' · ' + dUpper : '');
    var kanji = getDowKanji(dow);
    var countLabel = pad2(showCount) + ' SHOW' + (showCount === 1 ? '' : 'S');

    return (
      '<div class="date-banner' + (isHol ? ' is-holiday' : '') + '">' +
        '<div class="date-banner-inner">' +
          '<div class="date-banner-left">' +
            '<span class="date-num">' + escHtml(dayNum) + '</span>' +
            '<div class="date-stack">' +
              '<span class="date-mon-dow">' + escHtml(monYearDow) + '</span>' +
              (holLabel ? '<span class="date-holiday-lbl">' + escHtml(holLabel) + '</span>' : '') +
            '</div>' +
            (kanji ? '<span class="date-kanji' + (isHol ? ' is-holiday' : '') + '">' + escHtml(kanji) + '</span>' : '') +
          '</div>' +
          '<span class="date-count">' + escHtml(countLabel) + '</span>' +
        '</div>' +
      '</div>'
    );
  }

  function renderSchedule() {
    var filtered = filterConcerts();
    var total = filtered.length;
    var activeFilters = hasActiveFilters();
    var autoExpand = state.showAll || activeFilters || state.dateTab !== 'all';
    var visible = autoExpand ? filtered : filtered.slice(0, INITIAL_LIMIT);

    renderHighlightsStrip();
    syncLayoutModeUi();

    // Sync filter badge & venue chip
    if (elFilterBadge) {
      elFilterBadge.hidden = !(state.region || state.city || state.ticket || state.type || state.venue);
    }

    if (elVenueChip && elVenueChipText) {
      if (state.venue) {
        var fv = getVenue(state.venue);
        elVenueChipText.textContent = 'Venue: ' + (fv ? fv.name : state.venue);
        elVenueChip.hidden = false;
      } else {
        elVenueChip.hidden = true;
      }
    }

    if (elSavedBar) {
      elSavedBar.hidden = state.dateTab !== 'saved';
    }

    if (elResultsSummary) {
      if (total === 0) {
        elResultsSummary.textContent = state.dateTab === 'saved'
          ? 'No saved shows yet'
          : '0 matching concerts';
      } else if (visible.length < total) {
        elResultsSummary.textContent = 'Showing ' + visible.length + ' of ' + total + ' concerts (chronological)';
      } else {
        elResultsSummary.textContent = total + ' concert' + (total === 1 ? '' : 's');
      }
    }

    if (visible.length === 0) {
      elScheduleList.innerHTML =
        '<div class="empty-state">' +
        (state.dateTab === 'saved'
          ? 'Tap ☆ on any ticket stub to build your pocket itinerary, then copy a shareable link.'
          : 'No concerts match the current filters.') +
        '</div>';
      return;
    }

    var groups = [];
    var groupByDate = {};
    var k, c, grp;
    for (k = 0; k < visible.length; k++) {
      c = visible[k];
      if (!groupByDate.hasOwnProperty(c.date)) {
        grp = { date: c.date, dow: c.dow, items: [] };
        groupByDate[c.date] = grp;
        groups.push(grp);
      }
      groupByDate[c.date].items.push(c);
    }

    var html = '';
    var g, j, firstC, isGw, isHol, holLabel;
    for (g = 0; g < groups.length; g++) {
      grp = groups[g];
      firstC = grp.items[0];
      isGw = isGoldenWeek(firstC);
      isHol = isHolidayDate(grp.date, grp.dow, isGw);
      holLabel = getHolidayLabel(grp.date, grp.dow, isGw);

      html += '<section class="date-group">';
      html += buildDateBannerHtml(grp.date, grp.dow, isHol, holLabel, grp.items.length);
      html += '<div class="date-grid">';
      for (j = 0; j < grp.items.length; j++) {
        html += renderTicketSafeCard(grp.items[j]);
      }
      html += '</div></section>';
    }

    if (visible.length < total) {
      var remaining = total - visible.length;
      html +=
        '<div class="show-all-wrap">' +
        '<button type="button" id="btn-show-all" class="show-all-btn">Show all ' + total + ' concerts (+' + remaining + ' more)</button>' +
        '</div>';
    }

    elScheduleList.innerHTML = html;
  }

  function renderTicketSafeCard(c) {
    return renderConcertCard(c);
  }

  function renderTbdTours() {
    if (!elTbdList) return;
    if (TBD_TOURS.length === 0) {
      elTbdList.innerHTML = '<div class="empty-state">No pending tours listed.</div>';
      return;
    }
    var html = '';
    for (var k = 0; k < TBD_TOURS.length; k++) {
      var t = TBD_TOURS[k];
      var u = safeUrl(t.url);
      var bandLine = t.band + (t.band_jp && t.band_jp !== t.band ? ' (' + t.band_jp + ')' : '');
      var titleLine = t.title ? ' — ' + t.title : '';
      var citiesLine = isArray(t.cities) && t.cities.length > 0 ? t.cities.join(', ') : '';
      var winParts = [];
      if (t.window) winParts.push(t.window);
      if (citiesLine) winParts.push(citiesLine);
      html +=
        '<div class="tbd-col">' +
          '<article class="tbd-item">' +
            artistBadgeHtml(t.band, 48, 'tbd-badge', '') +
            '<div class="tbd-body">' +
              '<div class="tbd-head">' + escHtml(bandLine + titleLine) + '</div>' +
              (winParts.length > 0 ? '<div class="tbd-window">' + escHtml(winParts.join(' · ')) + '</div>' : '') +
              (t.notes ? '<div class="tbd-notes">' + escHtml(t.notes) + '</div>' : '') +
              (u ? '<a class="tbd-link" href="' + escHtml(u) + '" target="_blank" rel="noopener noreferrer">Official announcement →</a>' : '') +
            '</div>' +
          '</article>' +
        '</div>';
    }
    elTbdList.innerHTML = html;
  }

  // View Switching (Shows vs Map)
  function setView(viewName, targetVenueId) {
    state.view = viewName === 'map' ? 'map' : 'shows';
    if (state.view === 'map') {
      elViewShows.hidden = true;
      elViewMap.hidden = false;
      addClass(elTabMap, 'is-active');
      removeClass(elTabShows, 'is-active');
      openMapView(targetVenueId);
    } else {
      elViewMap.hidden = true;
      elViewShows.hidden = false;
      addClass(elTabShows, 'is-active');
      removeClass(elTabMap, 'is-active');
    }
  }

  // Lazy-Loaded Leaflet Map
  function ensureLeafletLoaded(cb) {
    if (leafletStatus === 'ready' && typeof window.L !== 'undefined') {
      cb(true);
      return;
    }
    if (leafletStatus === 'error') {
      cb(false);
      return;
    }
    leafletCallbacks.push(cb);
    if (leafletStatus === 'loading') {
      return;
    }
    leafletStatus = 'loading';

    var cssLink = document.createElement('link');
    cssLink.rel = 'stylesheet';
    cssLink.href = LEAFLET_CSS;
    cssLink.setAttribute('crossorigin', '');
    document.head.appendChild(cssLink);

    var done = false;
    var timeoutId = setTimeout(function () {
      if (done) return;
      done = true;
      finishLeafletLoad(typeof window.L !== 'undefined');
    }, 8000);

    var script = document.createElement('script');
    script.src = LEAFLET_JS;
    script.setAttribute('crossorigin', '');
    script.onload = function () {
      if (done) return;
      done = true;
      clearTimeout(timeoutId);
      finishLeafletLoad(typeof window.L !== 'undefined');
    };
    script.onerror = function () {
      if (done) return;
      done = true;
      clearTimeout(timeoutId);
      finishLeafletLoad(false);
    };
    document.body.appendChild(script);
  }

  function finishLeafletLoad(ok) {
    leafletStatus = ok ? 'ready' : 'error';
    var cbs = leafletCallbacks.slice(0);
    leafletCallbacks = [];
    for (var k = 0; k < cbs.length; k++) {
      cbs[k](ok);
    }
  }

  function openMapView(targetVenueId) {
    if (targetVenueId) {
      state.selectedVenueId = targetVenueId;
    }
    ensureLeafletLoaded(function (ok) {
      if (!ok) {
        renderMapFallback();
        if (state.selectedVenueId) {
          renderVenueSheet(state.selectedVenueId);
        }
        return;
      }
      initLeafletMap();
      renderMapMarkers(!!state.selectedVenueId);
      if (state.selectedVenueId) {
        renderVenueSheet(state.selectedVenueId);
        focusVenueOnMap(state.selectedVenueId);
      }
    });
  }

  function initLeafletMap() {
    if (mapInstance) {
      setTimeout(function () {
        if (mapInstance) mapInstance.invalidateSize();
      }, 60);
      return;
    }
    elMapCanvas.innerHTML = '';
    elMapCanvas.hidden = false;
    elMapFallback.hidden = true;

    mapInstance = window.L.map(elMapCanvas, {
      center: [36.2, 138.0],
      zoom: 5,
      preferCanvas: true,
      scrollWheelZoom: true
    });

    markerLayer = window.L.layerGroup().addTo(mapInstance);
    applyTileLayer();
  }

  function applyTileLayer() {
    if (!mapInstance || typeof window.L === 'undefined') return;
    if (tileLayer) {
      mapInstance.removeLayer(tileLayer);
    }
    tileErrorCount = 0;
    var isGsi = state.tileSource === 'gsi';
    if (elBtnTileSource) {
      elBtnTileSource.textContent = isGsi ? 'GSI' : 'OSM';
    }

    tileLayer = window.L.tileLayer(isGsi ? GSI_URL : OSM_URL, {
      attribution: isGsi ? GSI_ATTR : OSM_ATTR,
      maxZoom: isGsi ? 18 : 19
    });

    tileLayer.on('tileerror', function () {
      tileErrorCount += 1;
      if (state.tileSource === 'osm' && tileErrorCount >= 4) {
        state.tileSource = 'gsi';
        applyTileLayer();
        showToast('OSM tiles unavailable — switched to GSI Japan');
      }
    });

    tileLayer.addTo(mapInstance);
  }

  function venueMatchesMapCity(v, city) {
    if (!city || city === 'all') return true;
    return v.city === city || v.prefecture === city;
  }

  function getShowsForVenue(venueId) {
    var list = [];
    for (var k = 0; k < CONCERTS.length; k++) {
      if (CONCERTS[k].venue_id === venueId) {
        list.push(CONCERTS[k]);
      }
    }
    return list;
  }

  function renderMapMarkers(skipFit) {
    if (!mapInstance || !markerLayer || typeof window.L === 'undefined') return;
    markerLayer.clearLayers();
    markersByVenueId = {};

    var accent = isDarkMode() ? '#E83B42' : '#C41E28';
    var ink = isDarkMode() ? '#F3EEE6' : '#141312';
    var bounds = [];
    var venueCount = 0;

    for (var k = 0; k < VENUES.length; k++) {
      var v = VENUES[k];
      if (!venueHasCoords(v)) continue;
      if (!venueMatchesMapCity(v, state.mapCity)) continue;

      var shows = getShowsForVenue(v.id);
      if (shows.length === 0) continue;

      venueCount += 1;
      var isSelected = state.selectedVenueId === v.id;
      var radius = isSelected ? 9 : (shows.length >= 4 ? 7 : 5.5);

      var marker = window.L.circleMarker([v.lat, v.lng], {
        radius: radius,
        color: isSelected ? ink : '#FFFFFF',
        weight: isSelected ? 2.5 : 1.5,
        fillColor: accent,
        fillOpacity: isSelected ? 1 : 0.88
      });

      (function (venueObj) {
        marker.on('click', function () {
          state.selectedVenueId = venueObj.id;
          renderMapMarkers(true);
          renderVenueSheet(venueObj.id);
        });
      })(v);

      marker.addTo(markerLayer);
      markersByVenueId[v.id] = marker;
      bounds.push([v.lat, v.lng]);
    }

    if (elMapCount) {
      elMapCount.textContent = venueCount + ' venue' + (venueCount === 1 ? '' : 's');
    }

    if (!skipFit) {
      if (state.mapCity !== 'all' && bounds.length > 0) {
        mapInstance.fitBounds(bounds, { padding: [28, 28], maxZoom: 14 });
      } else if (state.mapCity !== 'all' && CITY_BOUNDS.hasOwnProperty(state.mapCity)) {
        var cb = CITY_BOUNDS[state.mapCity];
        mapInstance.setView([cb[0], cb[1]], cb[2]);
      } else if (bounds.length > 0) {
        mapInstance.fitBounds(bounds, { padding: [24, 24], maxZoom: 12 });
      }
    }
  }

  function focusVenueOnMap(venueId) {
    var v = getVenue(venueId);
    if (!mapInstance || !venueHasCoords(v)) return;
    setTimeout(function () {
      if (mapInstance) {
        mapInstance.invalidateSize();
        mapInstance.setView([v.lat, v.lng], 15);
      }
    }, 60);
  }

  function renderMapFallback() {
    elMapCanvas.hidden = true;
    elMapFallback.hidden = false;

    var byCity = {};
    var cityOrder = [];
    var k, v, shows, cKey;

    for (k = 0; k < VENUES.length; k++) {
      v = VENUES[k];
      if (!venueHasCoords(v)) continue;
      if (!venueMatchesMapCity(v, state.mapCity)) continue;
      shows = getShowsForVenue(v.id);
      if (shows.length === 0) continue;
      cKey = v.prefecture && v.prefecture === 'Tokyo' ? 'Tokyo' : (v.city || v.prefecture || 'Other');
      if (!byCity[cKey]) {
        byCity[cKey] = [];
        cityOrder.push(cKey);
      }
      byCity[cKey].push({ venue: v, shows: shows });
    }

    cityOrder.sort();
    if (elMapCount) {
      elMapCount.textContent = 'Directory mode';
    }

    var html = '<div class="fallback-notice">Interactive map tiles unavailable (offline or CDN blocked). Use the city venue directory below with Apple Maps &amp; Google Maps links.</div>';
    for (k = 0; k < cityOrder.length; k++) {
      var cityName = cityOrder[k];
      var entries = byCity[cityName];
      html += '<h3 class="fallback-city-heading">' + escHtml(cityName) + ' (' + entries.length + ')</h3>';
      for (var j = 0; j < entries.length; j++) {
        var entry = entries[j];
        var vv = entry.venue;
        var appleUrl = 'https://maps.apple.com/?ll=' + vv.lat + ',' + vv.lng + '&q=' + encodeURIComponent(vv.name);
        var googleUrl = 'https://www.google.com/maps/search/?api=1&query=' + vv.lat + ',' + vv.lng;
        html +=
          '<div class="fallback-venue">' +
            '<div class="fallback-venue-name">' + escHtml(vv.name) + ' · ' + entry.shows.length + ' show' + (entry.shows.length === 1 ? '' : 's') + '</div>' +
            '<div class="fallback-venue-meta">' + escHtml([vv.city, vv.station].join(' · ')) + '</div>' +
            '<div class="fallback-venue-links">' +
              '<a href="' + escHtml(appleUrl) + '" target="_blank" rel="noopener noreferrer">Apple Maps</a>' +
              '<a href="' + escHtml(googleUrl) + '" target="_blank" rel="noopener noreferrer">Google Maps</a>' +
              '<a href="#venue-' + escHtml(vv.id) + '" data-fallback-venue="' + escHtml(vv.id) + '">Venue shows (' + entry.shows.length + ')</a>' +
            '</div>' +
          '</div>';
      }
    }
    elMapFallback.innerHTML = html;
  }

  function renderVenueSheet(venueId) {
    var v = getVenue(venueId);
    if (!v) {
      elVenueSheet.hidden = true;
      if (elMapLayout) removeClass(elMapLayout, 'has-sheet');
      return;
    }

    var shows = getShowsForVenue(v.id);
    elSheetName.textContent = v.name + (v.name_jp && v.name_jp !== v.name ? ' (' + v.name_jp + ')' : '');

    var subParts = [];
    if (v.area) subParts.push(v.area);
    if (v.city) subParts.push(v.city);
    if (v.prefecture && v.prefecture !== v.city) subParts.push(v.prefecture);
    elSheetSub.textContent = subParts.join(' · ');

    var metaHtml = '';
    if (v.station) {
      metaHtml +=
        '<div class="sheet-station-callout">' +
          '<span class="sheet-station-lbl">Nearest Station</span>' +
          '<strong class="sheet-station-val">' + escHtml(v.station) + '</strong>' +
        '</div>';
    }
    if (v.address) {
      metaHtml += '<div class="sheet-address"><strong>Address:</strong> ' + escHtml(v.address) + '</div>';
    }
    elSheetMeta.innerHTML = metaHtml;

    var actionsHtml = '<button type="button" class="sheet-filter-btn" id="btn-sheet-filter" data-filter-venue="' + escHtml(v.id) + '">Filter schedule to this venue (' + shows.length + ')</button>';
    if (venueHasCoords(v)) {
      var appleUrl = 'https://maps.apple.com/?ll=' + v.lat + ',' + v.lng + '&q=' + encodeURIComponent(v.name);
      var googleUrl = 'https://www.google.com/maps/search/?api=1&query=' + v.lat + ',' + v.lng;
      actionsHtml += '<a href="' + escHtml(appleUrl) + '" target="_blank" rel="noopener noreferrer">Apple Maps</a>';
      actionsHtml += '<a href="' + escHtml(googleUrl) + '" target="_blank" rel="noopener noreferrer">Google Maps</a>';
    }
    elSheetActions.innerHTML = actionsHtml;

    var showsHtml = '';
    for (var k = 0; k < shows.length; k++) {
      var s = shows[k];
      var saved = isConcertSaved(s.id);
      var timeStr = s.start ? s.start : 'TBA';
      showsHtml +=
        '<div class="sheet-show-item">' +
          artistBadgeHtml(s.band, 36, 'sheet-badge', '') +
          '<div class="sheet-show-main">' +
            '<div class="sheet-show-date">' + escHtml(formatDateHeading(s.date, s.dow)) + ' · ' + escHtml(timeStr) + '</div>' +
            '<div class="sheet-show-band">' + escHtml(s.band) + '</div>' +
            (s.title ? '<div class="sheet-show-title">' + escHtml(s.title) + '</div>' : '') +
            renderTicketLinksHtml(s, 'ticket-links') +
          '</div>' +
          '<button type="button" class="save-btn' + (saved ? ' is-saved' : '') + '" data-save-id="' + escHtml(s.id) + '" aria-pressed="' + (saved ? 'true' : 'false') + '" aria-label="Save concert">' + (saved ? '★' : '☆') + '</button>' +
        '</div>';
    }
    elSheetShows.innerHTML = showsHtml;
    elVenueSheet.hidden = false;
    if (elMapLayout) {
      addClass(elMapLayout, 'has-sheet');
    }
    if (mapInstance) {
      setTimeout(function () {
        if (mapInstance) mapInstance.invalidateSize();
      }, 60);
    }
  }

  function closeVenueSheet() {
    state.selectedVenueId = '';
    elVenueSheet.hidden = true;
    if (elMapLayout) {
      removeClass(elMapLayout, 'has-sheet');
    }
    if (mapInstance) {
      setTimeout(function () {
        if (mapInstance) {
          mapInstance.invalidateSize();
          renderMapMarkers(true);
        }
      }, 60);
    }
  }

  // Event Binding
  function bindEvents() {
    elTabShows.addEventListener('click', function () {
      setView('shows');
    });

    elTabMap.addEventListener('click', function () {
      setView('map');
    });

    elBrandHome.addEventListener('click', function (e) {
      e.preventDefault();
      setView('shows');
    });

    elBtnTheme.addEventListener('click', toggleTheme);

    // Gallery / List toggle
    if (elBtnModeGallery) {
      elBtnModeGallery.addEventListener('click', function () {
        state.layoutMode = 'gallery';
        syncLayoutModeUi();
      });
    }
    if (elBtnModeList) {
      elBtnModeList.addEventListener('click', function () {
        state.layoutMode = 'list';
        syncLayoutModeUi();
      });
    }

    // Date tabs
    var dateTabBtns = document.querySelectorAll('.date-tab');
    for (var k = 0; k < dateTabBtns.length; k++) {
      (function (btn) {
        btn.addEventListener('click', function () {
          var tab = btn.getAttribute('data-date-tab') || 'all';
          state.dateTab = tab;
          state.showAll = false;
          for (var j = 0; j < dateTabBtns.length; j++) {
            var active = dateTabBtns[j] === btn;
            if (active) {
              addClass(dateTabBtns[j], 'is-active');
              dateTabBtns[j].setAttribute('aria-selected', 'true');
            } else {
              removeClass(dateTabBtns[j], 'is-active');
              dateTabBtns[j].setAttribute('aria-selected', 'false');
            }
          }
          renderSchedule();
        });
      })(dateTabBtns[k]);
    }

    // Search
    elSearchInput.addEventListener('input', function () {
      if (searchTimer) clearTimeout(searchTimer);
      searchTimer = setTimeout(function () {
        state.q = elSearchInput.value || '';
        renderSchedule();
      }, 60);
    });

    // Featured Spring Highlights Strip click
    if (elHighlightsStrip) {
      elHighlightsStrip.addEventListener('click', function (e) {
        var btn = closestAttr(e.target, 'data-highlight-query');
        if (!btn) return;
        var q = btn.getAttribute('data-highlight-query') || '';
        state.q = q;
        state.dateTab = 'all';
        syncDateTabsUi();
        if (elSearchInput) {
          elSearchInput.value = q;
        }
        renderSchedule();
      });
    }

    // Filters drawer toggle
    elBtnFilters.addEventListener('click', function () {
      state.filtersOpen = !state.filtersOpen;
      elFiltersDrawer.hidden = !state.filtersOpen;
      elBtnFilters.setAttribute('aria-expanded', state.filtersOpen ? 'true' : 'false');
      if (state.filtersOpen) {
        addClass(elBtnFilters, 'is-open');
      } else {
        removeClass(elBtnFilters, 'is-open');
      }
    });

    elFilterRegion.addEventListener('change', function () {
      state.region = elFilterRegion.value || '';
      state.city = '';
      populateFilterOptions();
      renderSchedule();
    });

    elFilterCity.addEventListener('change', function () {
      state.city = elFilterCity.value || '';
      renderSchedule();
    });

    elFilterTicket.addEventListener('change', function () {
      state.ticket = elFilterTicket.value || '';
      renderSchedule();
    });

    elFilterType.addEventListener('change', function () {
      state.type = elFilterType.value || '';
      renderSchedule();
    });

    elBtnClearFilters.addEventListener('click', function () {
      state.q = '';
      state.region = '';
      state.city = '';
      state.ticket = '';
      state.type = '';
      state.venue = '';
      elSearchInput.value = '';
      elFilterTicket.value = '';
      populateFilterOptions();
      renderSchedule();
    });

    elVenueChipClear.addEventListener('click', function () {
      state.venue = '';
      renderSchedule();
    });

    elBtnCopyShare.addEventListener('click', copyShareLink);

    elBtnClearSaved.addEventListener('click', function () {
      state.savedIds = [];
      persistSavedIds();
      renderSchedule();
      showToast('Cleared saved shows');
    });

    // Delegated clicks inside Schedule list
    elScheduleList.addEventListener('click', function (e) {
      var detailsBtn = closestAttr(e.target, 'data-toggle-details');
      if (detailsBtn) {
        var cid = detailsBtn.getAttribute('data-toggle-details');
        var nextOpen = !state.expandedNotes[cid];
        state.expandedNotes[cid] = nextOpen;
        var card = detailsBtn.parentNode ? detailsBtn.parentNode.parentNode : null;
        var noteEl = card ? card.querySelector('.ticket-notes') : null;
        if (noteEl) {
          noteEl.hidden = !nextOpen;
        }
        detailsBtn.textContent = nextOpen ? 'Details −' : 'Details +';
        detailsBtn.setAttribute('aria-expanded', nextOpen ? 'true' : 'false');
        if (nextOpen) {
          addClass(detailsBtn, 'is-open');
        } else {
          removeClass(detailsBtn, 'is-open');
        }
        return;
      }

      var saveBtn = closestAttr(e.target, 'data-save-id');
      if (saveBtn) {
        toggleSavedConcert(saveBtn.getAttribute('data-save-id'));
        return;
      }

      var mapBtn = closestAttr(e.target, 'data-map-venue');
      if (mapBtn) {
        var vid = mapBtn.getAttribute('data-map-venue');
        state.mapCity = 'all';
        syncCityPillsUi();
        setView('map', vid);
        return;
      }

      var showAllBtn = e.target && e.target.id === 'btn-show-all' ? e.target : closestAttr(e.target, 'id');
      if (showAllBtn && showAllBtn.id === 'btn-show-all') {
        state.showAll = true;
        renderSchedule();
      }
    });

    // City jump pills on map
    elCityPills.addEventListener('click', function (e) {
      var pill = closestAttr(e.target, 'data-city');
      if (!pill) return;
      state.mapCity = pill.getAttribute('data-city') || 'all';
      state.selectedVenueId = '';
      elVenueSheet.hidden = true;
      if (elMapLayout) removeClass(elMapLayout, 'has-sheet');
      syncCityPillsUi();
      if (leafletStatus === 'error') {
        renderMapFallback();
      } else if (mapInstance) {
        setTimeout(function () {
          if (mapInstance) {
            mapInstance.invalidateSize();
            renderMapMarkers();
          }
        }, 30);
      }
    });

    elBtnTileSource.addEventListener('click', function () {
      state.tileSource = state.tileSource === 'osm' ? 'gsi' : 'osm';
      if (mapInstance) {
        applyTileLayer();
        showToast('Tiles: ' + (state.tileSource === 'osm' ? 'OpenStreetMap' : 'GSI Japan'));
      }
    });

    elBtnCloseSheet.addEventListener('click', closeVenueSheet);

    elVenueSheet.addEventListener('click', function (e) {
      var filterBtn = closestAttr(e.target, 'data-filter-venue');
      if (filterBtn) {
        state.venue = filterBtn.getAttribute('data-filter-venue') || '';
        state.dateTab = 'all';
        syncDateTabsUi();
        setView('shows');
        renderSchedule();
        return;
      }
      var saveBtn = closestAttr(e.target, 'data-save-id');
      if (saveBtn) {
        toggleSavedConcert(saveBtn.getAttribute('data-save-id'));
      }
    });

    elMapFallback.addEventListener('click', function (e) {
      var vLink = closestAttr(e.target, 'data-fallback-venue');
      if (vLink) {
        e.preventDefault();
        var vid = vLink.getAttribute('data-fallback-venue');
        state.selectedVenueId = vid;
        renderVenueSheet(vid);
      }
    });
  }

  function syncCityPillsUi() {
    var pills = elCityPills.querySelectorAll('.city-pill');
    for (var k = 0; k < pills.length; k++) {
      if ((pills[k].getAttribute('data-city') || 'all') === state.mapCity) {
        addClass(pills[k], 'is-active');
      } else {
        removeClass(pills[k], 'is-active');
      }
    }
  }

  function syncDateTabsUi() {
    var dateTabBtns = document.querySelectorAll('.date-tab');
    for (var k = 0; k < dateTabBtns.length; k++) {
      var isAct = (dateTabBtns[k].getAttribute('data-date-tab') || 'all') === state.dateTab;
      if (isAct) {
        addClass(dateTabBtns[k], 'is-active');
        dateTabBtns[k].setAttribute('aria-selected', 'true');
      } else {
        removeClass(dateTabBtns[k], 'is-active');
        dateTabBtns[k].setAttribute('aria-selected', 'false');
      }
    }
  }

  // Initialization
  function init() {
    if (elBrandSeal && window.VKEI_EMBLEMS && window.VKEI_EMBLEMS.brandSealSvg) {
      elBrandSeal.innerHTML = window.VKEI_EMBLEMS.brandSealSvg();
    }
    document.addEventListener('error', onBadgeImgError, true);
    syncThemeUi();
    syncLayoutModeUi();
    loadSavedIds();
    updateSavedCountUi();
    syncDateTabsUi();
    populateFilterOptions();
    bindEvents();
    renderSchedule();
    renderTbdTours();
  }

  init();
})();
