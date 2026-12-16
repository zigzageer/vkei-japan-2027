(function (root) {
  'use strict';

  var DEFAULT_BG = '#1A1918';
  var DEFAULT_FG = '#F5F2EB';
  var DEFAULT_AC = '#B8292F';

  var FONT_SERIF = "'Hiragino Mincho ProN', 'Yu Mincho', 'MS PMincho', Georgia, serif";
  var FONT_SANS = "-apple-system, BlinkMacSystemFont, 'Helvetica Neue', Arial, sans-serif";

  var SHAPE_ALIAS = {
    seal: 'hanko',
    crest: 'diamond',
    frame: 'tanzaku'
  };

  var SHAPE_KANJI = {
    eclipse: '影',
    rings: '響',
    diamond: '華',
    hanko: '祭',
    slash: '黒',
    crescent: '月',
    ripple: '音',
    grid: '夜',
    sunburst: '光',
    tanzaku: '紅'
  };

  var SHAPE_STAGE = {
    eclipse:  { cx: 38, cy: 52, sx: 7,  sy: 12, sa: 'start', narrow: false },
    rings:    { cx: 52, cy: 48, sx: 89, sy: 89, sa: 'end',   narrow: false },
    diamond:  { cx: 48, cy: 48, sx: 89, sy: 13, sa: 'end',   narrow: true  },
    hanko:    { cx: 48, cy: 39, sx: 78, sy: 20, sa: 'end',   narrow: false },
    slash:    { cx: 48, cy: 48, sx: 7,  sy: 13, sa: 'start', narrow: false },
    crescent: { cx: 46, cy: 48, sx: 7,  sy: 12, sa: 'start', narrow: false },
    ripple:   { cx: 52, cy: 54, sx: 6,  sy: 12, sa: 'start', narrow: false },
    grid:     { cx: 48, cy: 48, sx: 89, sy: 14, sa: 'end',   narrow: false },
    sunburst: { cx: 48, cy: 46, sx: 7,  sy: 12, sa: 'start', narrow: false },
    tanzaku:  { cx: 44, cy: 48, sx: 6,  sy: 13, sa: 'start', narrow: true  }
  };

  function escAttr(s) {
    return String(s || '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function hasJapaneseOrSymbol(s) {
    return /[\u3000-\u30ff\u4e00-\u9fff\uff00-\uffef\u2200-\u22ff]/.test(s);
  }

  function normalizeShape(shape) {
    var s = String(shape || 'eclipse').toLowerCase();
    if (SHAPE_ALIAS.hasOwnProperty(s)) {
      return SHAPE_ALIAS[s];
    }
    if (SHAPE_STAGE.hasOwnProperty(s)) {
      return s;
    }
    return 'eclipse';
  }

  function watermarkMarkup(shape, fg) {
    var f = escAttr(fg);
    var kanji = SHAPE_KANJI[shape] || '影';
    if (shape === 'eclipse') {
      return '<text x="90" y="88" text-anchor="end" font-size="84" font-weight="900" fill="' + f + '" fill-opacity="0.13" font-family="' + FONT_SERIF + '">' + kanji + '</text>';
    }
    if (shape === 'rings') {
      return '<text x="10" y="84" text-anchor="start" font-size="82" font-weight="900" fill="' + f + '" fill-opacity="0.14" font-family="' + FONT_SERIF + '">' + kanji + '</text>';
    }
    if (shape === 'diamond') {
      return '<text x="48" y="82" text-anchor="middle" font-size="84" font-weight="900" fill="' + f + '" fill-opacity="0.13" font-family="' + FONT_SERIF + '">' + kanji + '</text>';
    }
    if (shape === 'hanko') {
      return '<text x="52" y="70" text-anchor="middle" font-size="84" font-weight="900" fill="' + f + '" fill-opacity="0.14" font-family="' + FONT_SERIF + '">' + kanji + '</text>';
    }
    if (shape === 'slash') {
      return '<text x="8" y="78" text-anchor="start" font-size="86" font-weight="900" fill="' + f + '" fill-opacity="0.14" font-family="' + FONT_SERIF + '">' + kanji + '</text>';
    }
    if (shape === 'crescent') {
      return '<text x="88" y="86" text-anchor="end" font-size="86" font-weight="900" fill="' + f + '" fill-opacity="0.14" font-family="' + FONT_SERIF + '">' + kanji + '</text>';
    }
    if (shape === 'ripple') {
      return '<text x="6" y="90" text-anchor="start" font-size="84" font-weight="900" fill="' + f + '" fill-opacity="0.14" font-family="' + FONT_SERIF + '">' + kanji + '</text>';
    }
    if (shape === 'grid') {
      return '<text x="88" y="84" text-anchor="end" font-size="84" font-weight="900" fill="' + f + '" fill-opacity="0.14" font-family="' + FONT_SERIF + '">' + kanji + '</text>';
    }
    if (shape === 'sunburst') {
      return '<text x="88" y="88" text-anchor="end" font-size="84" font-weight="900" fill="' + f + '" fill-opacity="0.14" font-family="' + FONT_SERIF + '">' + kanji + '</text>';
    }
    return '<text x="44" y="84" text-anchor="middle" font-size="84" font-weight="900" fill="' + f + '" fill-opacity="0.14" font-family="' + FONT_SERIF + '">' + kanji + '</text>';
  }

  function motifMarkup(shape, bg, fg, ac) {
    var b = escAttr(bg);
    var f = escAttr(fg);
    var a = escAttr(ac);
    var wm = watermarkMarkup(shape, fg);

    if (shape === 'eclipse') {
      return '<rect width="96" height="96" fill="' + b + '"/>' +
        '<rect x="44" y="0" width="52" height="54" fill="' + a + '"/>' +
        '<circle cx="56" cy="40" r="36" fill="' + a + '" fill-opacity="0.28" stroke="' + a + '" stroke-width="2.5"/>' +
        wm +
        '<circle cx="38" cy="52" r="29" fill="' + b + '" stroke="' + f + '" stroke-width="1" stroke-opacity="0.45"/>' +
        '<line x1="0" y1="16" x2="96" y2="16" stroke="' + f + '" stroke-width="0.9" stroke-opacity="0.35"/>' +
        '<line x1="44" y1="0" x2="44" y2="54" stroke="' + b + '" stroke-width="1.5"/>' +
        '<circle cx="78" cy="10" r="2.2" fill="' + b + '"/>';
    }
    if (shape === 'rings') {
      return '<rect width="96" height="96" fill="' + b + '"/>' +
        '<rect x="0" y="0" width="30" height="96" fill="' + a + '"/>' +
        wm +
        '<circle cx="52" cy="48" r="42" fill="none" stroke="' + f + '" stroke-width="0.9" stroke-opacity="0.35"/>' +
        '<circle cx="52" cy="48" r="32" fill="none" stroke="' + a + '" stroke-width="3.5"/>' +
        '<circle cx="52" cy="48" r="24" fill="' + b + '" stroke="' + f + '" stroke-width="1" stroke-opacity="0.55"/>' +
        '<line x1="0" y1="48" x2="28" y2="48" stroke="' + b + '" stroke-width="1.5"/>' +
        '<line x1="76" y1="48" x2="96" y2="48" stroke="' + f + '" stroke-width="0.9" stroke-opacity="0.35"/>' +
        '<line x1="52" y1="0" x2="52" y2="16" stroke="' + a + '" stroke-width="1.5"/>';
    }
    if (shape === 'diamond') {
      return '<rect width="96" height="96" fill="' + b + '"/>' +
        '<polygon points="0,0 44,0 0,44" fill="' + a + '"/>' +
        '<polygon points="96,52 96,96 52,96" fill="' + a + '"/>' +
        wm +
        '<polygon points="48,10 86,48 48,86 10,48" fill="none" stroke="' + a + '" stroke-width="2.5"/>' +
        '<polygon points="48,18 78,48 48,78 18,48" fill="' + b + '" stroke="' + f + '" stroke-width="0.95" stroke-opacity="0.5"/>' +
        '<path d="M48 0v10M48 86v10M0 48h10M86 48h10" stroke="' + a + '" stroke-width="1.5"/>' +
        '<line x1="0" y1="18" x2="96" y2="18" stroke="' + f + '" stroke-width="0.8" stroke-opacity="0.28"/>';
    }
    if (shape === 'hanko') {
      return '<rect width="96" height="96" fill="' + b + '"/>' +
        '<rect x="0" y="70" width="96" height="26" fill="' + a + '"/>' +
        wm +
        '<path d="M10 6h76l4 4v56H6V10z" fill="' + b + '" stroke="' + a + '" stroke-width="3.75"/>' +
        '<rect x="15" y="11" width="66" height="49" fill="none" stroke="' + f + '" stroke-width="0.9" stroke-opacity="0.45"/>' +
        '<path d="M4 24h6M86 24h6M4 44h6M86 44h6" stroke="' + b + '" stroke-width="2.5"/>' +
        '<rect x="10" y="81" width="24" height="3" fill="' + b + '"/>';
    }
    if (shape === 'slash') {
      return '<rect width="96" height="96" fill="' + b + '"/>' +
        '<polygon points="34,0 96,0 96,62" fill="' + a + '"/>' +
        '<polygon points="0,58 0,96 38,96" fill="' + a + '"/>' +
        wm +
        '<line x1="0" y1="50" x2="50" y2="0" stroke="' + f + '" stroke-width="1.2" stroke-opacity="0.5"/>' +
        '<line x1="46" y1="96" x2="96" y2="46" stroke="' + f + '" stroke-width="1.2" stroke-opacity="0.5"/>' +
        '<line x1="0" y1="78" x2="96" y2="78" stroke="' + f + '" stroke-width="0.85" stroke-opacity="0.3"/>' +
        '<circle cx="80" cy="16" r="2.2" fill="' + b + '"/>';
    }
    if (shape === 'crescent') {
      return '<rect width="96" height="96" fill="' + b + '"/>' +
        '<rect x="56" y="0" width="40" height="96" fill="' + a + '"/>' +
        wm +
        '<path d="M46 10A38 38 0 0 0 46 86A26 38 0 0 1 46 10z" fill="' + a + '"/>' +
        '<path d="M56 14A34 34 0 0 1 56 82A22 34 0 0 0 56 14z" fill="' + b + '"/>' +
        '<circle cx="46" cy="48" r="22" fill="' + b + '" stroke="' + f + '" stroke-width="0.9" stroke-opacity="0.45"/>' +
        '<line x1="0" y1="16" x2="56" y2="16" stroke="' + f + '" stroke-width="0.85" stroke-opacity="0.32"/>' +
        '<line x1="56" y1="16" x2="96" y2="16" stroke="' + b + '" stroke-width="1.5"/>';
    }
    if (shape === 'ripple') {
      return '<rect width="96" height="96" fill="' + b + '"/>' +
        '<rect x="0" y="0" width="96" height="18" fill="' + a + '"/>' +
        '<rect x="0" y="0" width="26" height="18" fill="' + b + '"/>' +
        wm +
        '<circle cx="52" cy="54" r="48" fill="none" stroke="' + f + '" stroke-width="0.85" stroke-opacity="0.26"/>' +
        '<circle cx="52" cy="54" r="39" fill="none" stroke="' + a + '" stroke-width="2.2"/>' +
        '<circle cx="52" cy="54" r="30" fill="none" stroke="' + f + '" stroke-width="1" stroke-opacity="0.45"/>' +
        '<circle cx="52" cy="54" r="22" fill="' + b + '" stroke="' + a + '" stroke-width="1.6"/>' +
        '<line x1="0" y1="18" x2="96" y2="18" stroke="' + f + '" stroke-width="0.9" stroke-opacity="0.4"/>' +
        '<line x1="0" y1="54" x2="30" y2="54" stroke="' + f + '" stroke-width="0.85" stroke-opacity="0.32"/>';
    }
    if (shape === 'grid') {
      return '<rect width="96" height="96" fill="' + b + '"/>' +
        '<rect x="0" y="0" width="22" height="22" fill="' + a + '"/>' +
        '<rect x="74" y="22" width="22" height="26" fill="' + a + '"/>' +
        '<rect x="74" y="74" width="22" height="22" fill="' + a + '"/>' +
        wm +
        '<line x1="22" y1="0" x2="22" y2="96" stroke="' + f + '" stroke-width="1" stroke-opacity="0.42"/>' +
        '<line x1="74" y1="0" x2="74" y2="96" stroke="' + f + '" stroke-width="1" stroke-opacity="0.42"/>' +
        '<line x1="0" y1="22" x2="96" y2="22" stroke="' + f + '" stroke-width="1" stroke-opacity="0.42"/>' +
        '<line x1="0" y1="74" x2="96" y2="74" stroke="' + f + '" stroke-width="1" stroke-opacity="0.42"/>' +
        '<line x1="0" y1="48" x2="22" y2="48" stroke="' + f + '" stroke-width="0.9" stroke-opacity="0.35"/>' +
        '<line x1="48" y1="74" x2="48" y2="96" stroke="' + f + '" stroke-width="0.9" stroke-opacity="0.35"/>';
    }
    if (shape === 'sunburst') {
      return '<rect width="96" height="96" fill="' + b + '"/>' +
        '<rect x="0" y="76" width="38" height="20" fill="' + a + '"/>' +
        wm +
        '<g stroke="' + a + '" stroke-width="2.4" stroke-linecap="butt">' +
        '<line x1="48" y1="46" x2="106" y2="46"/>' +
        '<line x1="48" y1="46" x2="98" y2="75"/>' +
        '<line x1="48" y1="46" x2="77" y2="96"/>' +
        '<line x1="48" y1="46" x2="48" y2="104"/>' +
        '<line x1="48" y1="46" x2="19" y2="96"/>' +
        '<line x1="48" y1="46" x2="-2" y2="75"/>' +
        '<line x1="48" y1="46" x2="-10" y2="46"/>' +
        '<line x1="48" y1="46" x2="-2" y2="17"/>' +
        '<line x1="48" y1="46" x2="19" y2="-4"/>' +
        '<line x1="48" y1="46" x2="48" y2="-12"/>' +
        '<line x1="48" y1="46" x2="77" y2="-4"/>' +
        '<line x1="48" y1="46" x2="98" y2="17"/>' +
        '</g>' +
        '<circle cx="48" cy="46" r="23" fill="' + b + '" stroke="' + f + '" stroke-width="1" stroke-opacity="0.55"/>' +
        '<line x1="0" y1="76" x2="96" y2="76" stroke="' + f + '" stroke-width="0.9" stroke-opacity="0.4"/>' +
        '<line x1="0" y1="16" x2="96" y2="16" stroke="' + f + '" stroke-width="0.8" stroke-opacity="0.25"/>' +
        '<circle cx="48" cy="27" r="2.2" fill="' + a + '"/>';
    }
    return '<rect width="96" height="96" fill="' + b + '"/>' +
      '<rect x="76" y="0" width="20" height="96" fill="' + a + '"/>' +
      wm +
      '<rect x="20" y="6" width="48" height="84" fill="' + b + '" stroke="' + a + '" stroke-width="2.2"/>' +
      '<line x1="25" y1="18" x2="63" y2="18" stroke="' + f + '" stroke-width="1" stroke-opacity="0.5"/>' +
      '<line x1="25" y1="78" x2="63" y2="78" stroke="' + f + '" stroke-width="1" stroke-opacity="0.5"/>' +
      '<line x1="72" y1="6" x2="72" y2="90" stroke="' + f + '" stroke-width="0.85" stroke-opacity="0.32"/>' +
      '<line x1="76" y1="18" x2="96" y2="18" stroke="' + b + '" stroke-width="1.5"/>' +
      '<line x1="76" y1="78" x2="96" y2="78" stroke="' + b + '" stroke-width="1.5"/>' +
      '<circle cx="44" cy="11.5" r="2" fill="' + a + '"/>';
  }

  function renderCrestSvg(art, size) {
    var data = art || {};
    var px = parseInt(size, 10) || 56;
    var shape = normalizeShape(data.shape);
    var stage = SHAPE_STAGE[shape];
    var bg = data.bg || DEFAULT_BG;
    var fg = data.fg || DEFAULT_FG;
    var ac = data.accent || DEFAULT_AC;
    var label = String(data.mono || data.abbr || '音');
    var isJp = hasJapaneseOrSymbol(label);
    var len = label.length;
    var fs = len <= 1 ? 36 : (len === 2 ? 27 : 20);
    if (stage.narrow && len >= 2) {
      fs = len === 2 ? 23 : 18;
    }
    var ty = stage.cy + Math.round(fs * 0.35);
    var fontFamily = isJp ? FONT_SERIF : FONT_SANS;
    var ls = (!isJp && len >= 2) ? ' letter-spacing="0.04em"' : '';

    return '<svg class="artist-crest" xmlns="http://www.w3.org/2000/svg" width="' + px + '" height="' + px + '" viewBox="0 0 96 96" overflow="hidden" aria-hidden="true" focusable="false">' +
      motifMarkup(shape, bg, fg, ac) +
      '<text x="' + stage.sx + '" y="' + stage.sy + '" text-anchor="' + stage.sa + '" font-size="7.5" font-weight="700" letter-spacing="0.08em" fill="' + escAttr(fg) + '" fill-opacity="0.74" font-family="' + FONT_SANS + '">&#39;27</text>' +
      '<text x="' + stage.cx + '" y="' + ty + '" text-anchor="middle" font-size="' + fs + '" font-weight="700"' + ls + ' fill="' + escAttr(fg) + '" font-family="' + fontFamily + '">' +
      escAttr(label) + '</text></svg>';
  }

  function brandSealSvg() {
    return '<svg class="brand-hanko" xmlns="http://www.w3.org/2000/svg" width="22" height="22" viewBox="0 0 22 22" aria-hidden="true" focusable="false">' +
      '<path d="M2.5 1h17L21 2.5v17L19.5 21h-17L1 19.5v-17z" fill="#C41E28"/>' +
      '<rect x="10.1" y="3.5" width="1.8" height="2" fill="#FBF9F5"/>' +
      '<rect x="5.2" y="6.3" width="11.6" height="1.6" fill="#FBF9F5"/>' +
      '<rect x="7.3" y="8.3" width="1.6" height="2" fill="#FBF9F5"/>' +
      '<rect x="13.1" y="8.3" width="1.6" height="2" fill="#FBF9F5"/>' +
      '<rect x="4" y="10.7" width="14" height="1.6" fill="#FBF9F5"/>' +
      '<rect x="6.6" y="13.4" width="8.8" height="4.8" fill="none" stroke="#FBF9F5" stroke-width="1.45"/>' +
      '<rect x="7" y="15.2" width="8" height="1.15" fill="#FBF9F5"/>' +
      '</svg>';
  }

  root.VKEI_EMBLEMS = {
    renderCrestSvg: renderCrestSvg,
    brandSealSvg: brandSealSvg
  };
})(window);
