/* Browser port of skills/titan-design/scripts/contrast.py (WCAG 2.2 contrast ratio).
   Supported subset: hex colours (#rgb, #rgba, #rrggbb, #rrggbbaa) and the keywords black, white and
   transparent. rgb() is not supported here (the Python tool supports it). Alpha is composited over an
   opaque background, exactly as contrast.py does. Ratios are compared unrounded.
   Parity with contrast.py is checked on every page load against values computed at build time, and by
   tests/test_titan_launch.py through website/tests/contrast_parity.mjs. */
(function (root) {
  "use strict";
  var THRESHOLDS = { "text": 4.5, "large-text": 3.0, "ui": 3.0, "aaa-text": 7.0, "aaa-large-text": 4.5 };
  var KEYWORDS = { black: [0, 0, 0, 1], white: [255, 255, 255, 1], transparent: [0, 0, 0, 0] };
  var HEX = /^#([0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})$/;

  function parse(text) {
    if (typeof text !== "string") { throw new Error("colour must be text"); }
    var s = text.trim().toLowerCase();
    if (Object.prototype.hasOwnProperty.call(KEYWORDS, s)) { return KEYWORDS[s].slice(); }
    var m = HEX.exec(s);
    if (!m) { throw new Error("unsupported colour: use #rgb, #rgba, #rrggbb or #rrggbbaa"); }
    var h = m[1];
    if (h.length === 3 || h.length === 4) { h = h.split("").map(function (c) { return c + c; }).join(""); }
    var r = parseInt(h.slice(0, 2), 16), g = parseInt(h.slice(2, 4), 16), b = parseInt(h.slice(4, 6), 16);
    var a = h.length === 8 ? parseInt(h.slice(6, 8), 16) / 255 : 1;
    return [r, g, b, a];
  }

  function linear(c8) {
    var c = c8 / 255;
    return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
  }

  function luminance(rgb) {
    return 0.2126 * linear(rgb[0]) + 0.7152 * linear(rgb[1]) + 0.0722 * linear(rgb[2]);
  }

  function ratio(fg, bg) {
    var b = parse(bg);
    if (b[3] < 1) { throw new Error("background must be opaque"); }
    var f = parse(fg), a = f[3];
    var comp = [0, 1, 2].map(function (i) { return f[i] * a + b[i] * (1 - a); });
    var l1 = luminance(comp), l2 = luminance(b);
    var hi = Math.max(l1, l2), lo = Math.min(l1, l2);
    return (hi + 0.05) / (lo + 0.05);
  }

  function evaluate(r) {
    var out = {};
    Object.keys(THRESHOLDS).forEach(function (k) { out[k] = r >= THRESHOLDS[k]; });
    return out;
  }

  root.TitanContrast = { parse: parse, ratio: ratio, evaluate: evaluate, THRESHOLDS: THRESHOLDS };
})(typeof window !== "undefined" ? window : globalThis);
