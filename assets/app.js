/* GrokTitan website behaviour. Progressive enhancement only: every page is complete without this file.
   No network access (the Content Security Policy forbids it), no storage, no innerHTML: all DOM is built
   with createElement and textContent, so data can never become markup. */
(function () {
  "use strict";
  var doc = document;
  doc.documentElement.classList.remove("no-js");
  doc.documentElement.classList.add("js");

  function $(sel, ctx) { return (ctx || doc).querySelector(sel); }
  function $$(sel, ctx) { return Array.prototype.slice.call((ctx || doc).querySelectorAll(sel)); }
  function data(id) { var n = doc.getElementById(id); return n ? JSON.parse(n.textContent) : null; }
  function el(tag, attrs, kids) {
    var n = doc.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) {
      if (k === "text") { n.textContent = attrs[k]; } else if (k === "cls") { n.className = attrs[k]; } else { n.setAttribute(k, attrs[k]); }
    });
    (kids || []).forEach(function (c) { if (c) { n.appendChild(typeof c === "string" ? doc.createTextNode(c) : c); } });
    return n;
  }
  function fmt(n) { return n === null || n === undefined ? "unknown" : Number(n).toLocaleString("en-US"); }
  var SHORT = { core: "Core", design: "Design", engineering: "Engineering", verify: "Verify", research: "Research",
    product: "Product", flux: "Flux", memory: "Memory", workflow: "Workflow" };
  function capNames(ids) { return ids.map(function (c) { return SHORT[c] || c; }).join(", "); }

  var live = el("div", { cls: "sr-only", "aria-live": "polite", id: "announce" });
  doc.body.appendChild(live);
  function announce(msg) { live.textContent = ""; window.setTimeout(function () { live.textContent = msg; }, 30); }

  /* ---------- navigation */
  var toggle = $(".nav-toggle"), nav = $("#site-nav");
  if (toggle && nav) {
    toggle.addEventListener("click", function () {
      var open = toggle.getAttribute("aria-expanded") !== "true";
      toggle.setAttribute("aria-expanded", String(open));
      nav.classList.toggle("open", open);
    });
    doc.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape" && nav.classList.contains("open")) {
        nav.classList.remove("open"); toggle.setAttribute("aria-expanded", "false"); toggle.focus();
      }
    });
  }

  /* ---------- copy buttons */
  function copyText(text, done) {
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(text).then(function () { done(true); }, function () { done(fallback(text)); });
    } else { done(fallback(text)); }
  }
  function fallback(text) {
    var ta = el("textarea", { "aria-hidden": "true", readonly: "" });
    ta.value = text; ta.className = "sr-only"; doc.body.appendChild(ta); ta.select();
    var ok = false;
    try { ok = doc.execCommand("copy"); } catch (e) { ok = false; }
    doc.body.removeChild(ta);
    return ok;
  }
  doc.addEventListener("click", function (ev) {
    var b = ev.target.closest ? ev.target.closest("[data-copy]") : null;
    if (!b) { return; }
    var code = b.closest(".cmd").querySelector("code");
    copyText(code.textContent, function (ok) {
      b.textContent = ok ? "Copied" : "Select";
      b.classList.toggle("done", ok);
      announce(ok ? "Copied to the clipboard. Nothing was run." : "Copy is unavailable here; select the text instead.");
      if (!ok) { var r = doc.createRange(); r.selectNodeContents(code); var s = window.getSelection(); s.removeAllRanges(); s.addRange(r); }
      window.setTimeout(function () { b.textContent = "Copy"; b.classList.remove("done"); }, 1800);
    });
  });

  /* ---------- tabs (capability explorer) */
  $$("[data-tabs]").forEach(function (box) {
    var tabs = $$('[role="tab"]', box);
    function select(tab, focus) {
      tabs.forEach(function (t) {
        var on = t === tab;
        t.setAttribute("aria-selected", String(on));
        t.tabIndex = on ? 0 : -1;
        doc.getElementById(t.getAttribute("aria-controls")).hidden = !on;
      });
      if (focus) { tab.focus(); }
      box.dispatchEvent(new CustomEvent("tabselect", { detail: doc.getElementById(tab.getAttribute("aria-controls")) }));
    }
    tabs.forEach(function (t, i) {
      t.addEventListener("click", function () {
        select(t, false);
        if (!box.hasAttribute("data-nohash") && history.replaceState) { history.replaceState(null, "", "#" + t.getAttribute("aria-controls")); }
      });
      t.addEventListener("keydown", function (ev) {
        var k = ev.key, n = null;
        if (k === "ArrowDown" || k === "ArrowRight") { n = tabs[(i + 1) % tabs.length]; }
        if (k === "ArrowUp" || k === "ArrowLeft") { n = tabs[(i - 1 + tabs.length) % tabs.length]; }
        if (k === "Home") { n = tabs[0]; }
        if (k === "End") { n = tabs[tabs.length - 1]; }
        if (n) { ev.preventDefault(); select(n, true); }
      });
    });
    var wanted = location.hash && $('[aria-controls="' + location.hash.slice(1) + '"]', box);
    select(wanted || tabs[0], false);
    if (wanted) { box.scrollIntoView(); }
  });

  /* ---------- motion preferences */
  var reduced = !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  var canObserve = "IntersectionObserver" in window;
  var motion = !reduced && canObserve;
  if (motion) { doc.documentElement.classList.add("motion"); }
  function timers() {
    var list = [];
    return { at: function (ms, fn) { list.push(window.setTimeout(fn, ms)); }, clear: function () { list.forEach(window.clearTimeout); list = []; } };
  }
  function onceVisible(node, fn, threshold) {
    if (!canObserve) { fn(); return; }
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { if (en.isIntersecting) { io.disconnect(); fn(); } });
    }, { threshold: threshold || 0.25 });
    io.observe(node);
  }
  function countUp(n) {
    var target = Number(n.getAttribute("data-count"));
    if (!motion || !target) { return; }
    var t0 = null, dur = 1300;
    var step = function (ts) {
      if (t0 === null) { t0 = ts; }
      var p = Math.min(1, (ts - t0) / dur), eased = 1 - Math.pow(1 - p, 3);
      n.textContent = fmt(Math.round(target * eased));
      if (p < 1) { window.requestAnimationFrame(step); }
    };
    window.requestAnimationFrame(step);
  }

  /* ---------- hero route monitor, with a self-running tour that can be paused (WCAG 2.2.2) */
  var heroData = data("hero-routes");
  if (heroData) {
    var dial = $(".dial"), instrument = $(".instrument");
    var maxScale = 0;
    Object.keys(heroData).forEach(function (k) { var r = heroData[k]; maxScale = Math.max(maxScale, r.initial, r.target || 0); });
    maxScale *= 1.08;
    var flash = function (node) { node.classList.remove("flash"); void node.offsetWidth; node.classList.add("flash"); };
    var show = function (id) {
      var r = heroData[id];
      $$(".node, .spoke", dial).forEach(function (n) {
        n.classList.toggle("on", r.capabilities.indexOf(n.getAttribute("data-cap")) !== -1);
      });
      $('[data-r="profile"]').textContent = r.profile.toUpperCase();
      $('[data-r="caps"]').textContent = capNames(r.capabilities);
      $('[data-r="initial"]').textContent = fmt(r.initial);
      $('[data-r="files"]').textContent = r.files_initial + (r.files_initial === 1 ? " file" : " files");
      $('[data-r="target"]').textContent = r.target === null ? "none set" : fmt(r.target);
      var v = $('[data-r="verdict"]');
      var over = r.target !== null && r.initial > r.target;
      v.textContent = r.target === null ? "no target" : (over ? "over" : "within");
      v.classList.toggle("over", over);
      var fill = $('[data-r="meter"]'), mark = $('[data-r="meter-target"]');
      fill.style.transform = "scaleX(" + (r.initial / maxScale).toFixed(4) + ")";
      fill.classList.toggle("over", over);
      mark.style.left = r.target === null ? "100%" : (100 * r.target / maxScale).toFixed(2) + "%";
      mark.hidden = r.target === null;
      $$(".readout .v").forEach(flash);
    };
    var radios = $$('input[name="hero-route"]');
    var tourBtn = $("[data-tour]"), tour = null, hovering = false, heroSeen = true;
    var setPaused = function (paused) {
      if (!tourBtn) { return; }
      if (paused) { tourBtn.setAttribute("data-paused", ""); } else { tourBtn.removeAttribute("data-paused"); }
      $(".tour-word", tourBtn).textContent = paused ? "Play tour" : "Pause tour";
    };
    var advance = function () {
      if (hovering || !heroSeen || doc.hidden) { return; }
      var i = 0;
      radios.forEach(function (r, k) { if (r.checked) { i = k; } });
      var next = radios[(i + 1) % radios.length];
      next.checked = true; show(next.value);
    };
    var startTour = function () { if (!tour) { tour = window.setInterval(advance, 4500); } setPaused(false); };
    var stopTour = function () { if (tour) { window.clearInterval(tour); tour = null; } setPaused(true); };
    radios.forEach(function (i) {
      i.addEventListener("change", function () { show(i.value); stopTour(); });
      if (i.checked) { show(i.value); }
    });
    if (tourBtn && !reduced) {
      tourBtn.hidden = false;
      tourBtn.addEventListener("click", function () { if (tour) { stopTour(); announce("Tour paused."); } else { advance(); startTour(); announce("Tour playing."); } });
      instrument.addEventListener("pointerenter", function () { hovering = true; });
      instrument.addEventListener("pointerleave", function () { hovering = false; });
      instrument.addEventListener("focusin", function () { hovering = true; });
      instrument.addEventListener("focusout", function () { hovering = false; });
      if (canObserve) {
        new IntersectionObserver(function (en) { heroSeen = en[0].isIntersecting; }).observe(instrument);
      }
      startTour();
    }
  }

  /* ---------- scroll reveals, count-ups, staggering */
  if (motion) {
    var groups = new Map();
    $$(".reveal").forEach(function (n) {
      var key = n.parentNode, i = groups.get(key) || 0;
      groups.set(key, i + 1);
      n.style.setProperty("--delay", Math.min(i, 8) * 0.07 + "s");
    });
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) { return; }
        en.target.classList.add("in");
        $$("[data-count]", en.target).forEach(function (c) { if (!c.closest(".wt-panel")) { countUp(c); } });
        io.unobserve(en.target);
      });
    }, { threshold: 0.12, rootMargin: "0px 0px -6% 0px" });
    $$(".reveal, .section-head").forEach(function (n) { io.observe(n); });
    $$(".ctx-list .bars .fill").forEach(function (f, i) { f.style.setProperty("--delay", i * 0.08 + "s"); });
  }

  /* ---------- anatomy of a request: steps light up in order */
  $$("[data-anatomy]").forEach(function (box) {
    var t = timers(), replay = $("[data-wt-replay]", box), current = null, started = false;
    var play = function (panel) {
      t.clear(); current = panel;
      if (!motion || !panel) { return; }
      var steps = $$(".wt-step", panel);
      panel.classList.remove("done");
      steps.forEach(function (s) { s.classList.remove("lit", "now"); });
      steps.forEach(function (s, i) {
        t.at(200 + i * 700, function () {
          steps.forEach(function (x) { x.classList.remove("now"); });
          s.classList.add("lit", "now");
          $$("[data-count]", s).forEach(countUp);
        });
      });
      t.at(200 + steps.length * 700 + 900, function () { steps.forEach(function (x) { x.classList.remove("now"); }); panel.classList.add("done"); });
    };
    box.addEventListener("tabselect", function (ev) { if (started) { play(ev.detail); } else { current = ev.detail; } });
    current = $(".wt-panel:not([hidden])", box);
    if (motion) {
      replay.hidden = false;
      replay.addEventListener("click", function () { play(current); });
      onceVisible(box, function () { started = true; play(current); }, 0.3);
    }
  });

  /* ---------- terminal replay of the real installer session */
  $$("[data-terminal]").forEach(function (fig) {
    var screen = $(".term-screen", fig), blocks = $$(".term-block", fig), chips = $$("[data-term-chip]", fig);
    var replay = $("[data-term-replay]", fig), t = timers();
    var follow = function () { screen.scrollTop = screen.scrollHeight; };
    var finish = function () {
      t.clear(); screen.classList.remove("playing");
      blocks.forEach(function (b) { b.classList.remove("pending"); $(".term-typed", b).classList.remove("typing"); });
      $$(".ln", fig).forEach(function (l) { l.classList.remove("pending"); });
      chips.forEach(function (c) { c.classList.remove("now"); c.classList.add("done"); });
    };
    var play = function () {
      t.clear(); screen.classList.add("playing"); screen.scrollTop = 0;
      blocks.forEach(function (b) { b.classList.add("pending"); $(".term-typed", b).classList.remove("typing"); });
      $$(".ln", fig).forEach(function (l) { l.classList.add("pending"); });
      chips.forEach(function (c) { c.classList.remove("now", "done"); });
      var at = 350;
      blocks.forEach(function (b, i) {
        var typed = $(".term-typed", b), n = typed.textContent.length, dur = Math.min(1700, 300 + n * 14);
        t.at(at, function () {
          b.classList.remove("pending");
          typed.style.setProperty("--n", String(n)); typed.style.setProperty("--dur", dur + "ms");
          typed.classList.add("typing");
          chips.forEach(function (c, j) { c.classList.toggle("now", j === i); c.classList.toggle("done", j < i); });
          follow();
        });
        at += dur + 250;
        t.at(at, function () { typed.classList.remove("typing"); });
        $$(".ln", b).forEach(function (l) { at += 55; t.at(at, function () { l.classList.remove("pending"); follow(); }); });
        at += 1100;
      });
      t.at(at, finish);
    };
    if (motion) {
      replay.hidden = false;
      replay.addEventListener("click", play);
      screen.addEventListener("keydown", function (ev) { if (ev.key === "Escape") { finish(); } });
      onceVisible(fig, play, 0.35);
    }
  });

  /* ---------- cursor glow on cards, scroll progress */
  if (!reduced) {
    doc.addEventListener("pointermove", function (ev) {
      var g = ev.target.closest ? ev.target.closest(".glow") : null;
      if (!g) { return; }
      var r = g.getBoundingClientRect();
      g.style.setProperty("--mx", (ev.clientX - r.left) + "px");
      g.style.setProperty("--my", (ev.clientY - r.top) + "px");
    }, { passive: true });
  }
  if (doc.documentElement.scrollHeight > window.innerHeight * 2) {
    var bar = el("div", { cls: "progress", "aria-hidden": "true" });
    doc.body.appendChild(bar);
    var ticking = false;
    var paint = function () {
      var h = doc.documentElement.scrollHeight - window.innerHeight;
      bar.style.transform = "scaleX(" + (h > 0 ? Math.min(1, window.scrollY / h) : 0).toFixed(4) + ")";
      ticking = false;
    };
    window.addEventListener("scroll", function () { if (!ticking) { ticking = true; window.requestAnimationFrame(paint); } }, { passive: true });
    paint();
  }

  /* ---------- example filter (how-to page) */
  var exChips = $$("[data-area].chip");
  if (exChips.length) {
    var cards = $$(".ex-card"), exCount = $("[data-ex-count]");
    exChips.forEach(function (c) {
      c.addEventListener("click", function () {
        var area = c.getAttribute("data-area"), shown = 0;
        exChips.forEach(function (x) { x.setAttribute("aria-pressed", String(x === c)); });
        cards.forEach(function (k) { var on = area === "all" || k.getAttribute("data-area") === area; k.hidden = !on; if (on) { shown += 1; } });
        exCount.textContent = shown + (shown === 1 ? " example request" : " example requests") + (area === "all" ? "" : " for " + area);
      });
    });
  }

  /* ---------- architecture explorer */
  var arch = data("arch-nodes");
  if (arch) {
    var detail = $("#arch-detail"), buttons = $$(".arch-node");
    var pick = function (b) {
      buttons.forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); });
      var n = arch[b.getAttribute("data-node")];
      while (detail.firstChild) { detail.removeChild(detail.firstChild); }
      detail.appendChild(el("h3", { text: n.name }));
      detail.appendChild(el("p", { text: n.text }));
      detail.appendChild(el("span", { cls: "src" }, ["Source: ", el("code", { text: n.src })]));
    };
    buttons.forEach(function (b) { b.addEventListener("click", function () { pick(b); }); });
    pick(buttons[1]);
  }

  /* ---------- routing lab */
  var grid = data("route-grid");
  if (grid) {
    var out = $("[data-route-out]");
    var ids = ["rt-category", "rt-complexity", "rt-risk", "rt-quality"];
    var render = function () {
      var key = ids.map(function (i) { return doc.getElementById(i).value; }).join("|");
      var r = grid.results[grid.index[key]];
      while (out.firstChild) { out.removeChild(out.firstChild); }
      if (!r) { out.appendChild(el("p", { text: "No precomputed route for this combination." })); return; }
      var checks = el("ul", { cls: "out-list" }, r.checks.map(function (c) {
        return el("li", {}, [el("span", { cls: "pill lvl-" + c[1], text: c[1] }), c[0].replace(/_/g, " "), el("span", { cls: "hint", text: " · " + c[2].replace("_", " ") })]);
      }));
      var phases = el("ul", { cls: "out-list" }, r.phases.map(function (p) {
        return el("li", { text: p[0] + ": " + (p[1].length ? capNames(p[1]) : "load only the capability whose check found a deficiency") +
          (p[2] || p[3] ? " (" + p[2] + " now, " + p[3] + " on demand)" : "") });
      }));
      var refs = el("ul", { cls: "out-list" }, r.load.map(function (x) { return el("li", {}, [el("code", { text: x })]); }));
      if (!r.load.length) { refs.appendChild(el("li", { text: "Core's SKILL.md only (already loaded on activation)" })); }
      out.appendChild(el("div", { cls: "out-grid" }, [
        el("div", {}, [el("p", { cls: "out-k", text: "Profile" }), el("p", { cls: "big-profile p-" + r.profile, text: r.profile.toUpperCase() }),
          el("p", { cls: "hint", text: r.planning + " · " + r.refinement + " refinement pass" + (r.refinement === 1 ? "" : "es") })]),
        el("div", {}, [el("p", { cls: "out-k", text: "Strategy" }), el("p", { cls: "out-v", text: r.strategy[0] + (r.strategy[1].length ? " + " + r.strategy[1].join(", ") : "") }),
          el("p", { cls: "hint", text: "Planning artifact: " + r.strategy[2] })]),
        el("div", {}, [el("p", { cls: "out-k", text: "Capabilities" }), el("p", { cls: "out-v", text: capNames(["core"].concat(r.primary, r.supporting)) })]),
        el("div", {}, [el("p", { cls: "out-k", text: "Planned instructions (no modes)" }), el("p", { cls: "out-v", text: fmt(r.initial) + " est. tokens loaded first" }),
          el("p", { cls: "hint", text: fmt(r.expanded) + " if every on-demand file were read" })]),
        el("div", { cls: "wide" }, [el("p", { cls: "out-k", text: "Why" }), el("ul", { cls: "out-list" }, r.rationale.concat(r.strategy[3]).map(function (w) { return el("li", { text: w }); }))]),
        el("div", {}, [el("p", { cls: "out-k", text: "Loaded with the route" }), refs, el("p", { cls: "hint", text: r.on_demand.length + " more on demand" })]),
        el("div", {}, [el("p", { cls: "out-k", text: "Checks" }), checks, el("p", { cls: "hint", text: "Best reachable status: " + r.ceiling.replace(/_/g, " ") })]),
        el("div", { cls: "wide" }, [el("p", { cls: "out-k", text: "Phases" }), phases])
      ]));
    };
    ids.forEach(function (i) { doc.getElementById(i).addEventListener("change", render); });
    render();
  }

  /* ---------- contrast lab */
  var parity = data("contrast-parity");
  if (parity && window.TitanContrast) {
    var C = window.TitanContrast;
    var fgHex = $("#c-fg-hex"), bgHex = $("#c-bg-hex"), fgPick = $("#c-fg"), bgPick = $("#c-bg");
    var spec = $("[data-specimen]"), errBox = $("[data-contrast-error]"), list = $("[data-thresholds]");
    var labels = { "text": "Normal text (AA)", "large-text": "Large text (AA)", "ui": "Interface parts (AA)", "aaa-text": "Normal text (AAA)", "aaa-large-text": "Large text (AAA)" };
    var calc = function () {
      try {
        var r = C.ratio(fgHex.value, bgHex.value), ev = C.evaluate(r);
        errBox.textContent = "";
        $("[data-ratio]").textContent = (Math.floor(r * 100) / 100).toFixed(2);
        spec.style.color = fgHex.value.trim(); spec.style.backgroundColor = bgHex.value.trim();
        while (list.firstChild) { list.removeChild(list.firstChild); }
        Object.keys(labels).forEach(function (k) {
          list.appendChild(el("li", { cls: ev[k] ? "pass" : "fail" }, [labels[k] + " ≥ " + C.THRESHOLDS[k], el("strong", { text: ev[k] ? "✓ Pass" : "✕ Fail" })]));
        });
        if (/^#[0-9a-f]{6}$/i.test(fgHex.value.trim())) { fgPick.value = fgHex.value.trim().toLowerCase(); }
        if (/^#[0-9a-f]{6}$/i.test(bgHex.value.trim())) { bgPick.value = bgHex.value.trim().toLowerCase(); }
      } catch (e) { errBox.textContent = e.message; }
    };
    fgPick.addEventListener("input", function () { fgHex.value = fgPick.value.toUpperCase(); calc(); });
    bgPick.addEventListener("input", function () { bgHex.value = bgPick.value.toUpperCase(); calc(); });
    fgHex.addEventListener("input", calc); bgHex.addEventListener("input", calc);
    $("[data-swap]").addEventListener("click", function () { var t = fgHex.value; fgHex.value = bgHex.value; bgHex.value = t; calc(); announce("Colours swapped"); });
    calc();
    var bad = parity.filter(function (p) {
      var r = C.ratio(p.fg, p.bg), ev = C.evaluate(r);
      return Math.abs(r - p.ratio) > 1e-6 || Object.keys(C.THRESHOLDS).some(function (k) { return ev[k] !== p[k]; });
    });
    var pn = $("[data-parity]");
    pn.textContent = bad.length ? "Parity FAILED: " + bad.length + " of " + parity.length + " reference ratios from contrast.py differ in this browser. Do not trust this calculator."
      : "Parity: this browser reproduced all " + parity.length + " reference ratios computed by contrast.py at build time.";
  }

  /* ---------- pattern explorer */
  var pdata = data("pattern-data");
  if (pdata) {
    var pout = $("[data-pattern-out]");
    var cards = {};
    $$(".pcard").forEach(function (c) { cards[c.getAttribute("data-pid") || ("fm:" + c.getAttribute("data-fid"))] = c; });
    var renderP = function () {
      var key = $("#pt-tag").value + "|" + $("#pt-risk").value, s = pdata.selections[key];
      while (pout.firstChild) { pout.removeChild(pout.firstChild); }
      var add = function (title, items, prefix) {
        pout.appendChild(el("h3", { cls: "step-h", text: title + " (" + items.length + ")" }));
        if (!items.length) { pout.appendChild(el("p", { cls: "hint", text: "Nothing matched, so nothing is loaded." })); return; }
        var wrap = el("div", { cls: "pcards" });
        items.forEach(function (it) {
          var src = cards[prefix + it[0]];
          var c = src.cloneNode(true); c.removeAttribute("id");
          c.insertBefore(el("p", { cls: "why", text: "Why: " + it[1].join("; ") }), c.firstChild);
          wrap.appendChild(c);
        });
        pout.appendChild(wrap);
      };
      add("Pattern cards", s.patterns, "");
      add("Failure modes", s.failure_modes, "fm:");
      if (s.omitted.patterns || s.omitted.failure_modes) {
        pout.appendChild(el("p", { cls: "hint", text: "Omitted by the selection limits: " + s.omitted.patterns + " patterns, " + s.omitted.failure_modes + " failure modes." }));
      }
    };
    $("#pt-tag").addEventListener("change", renderP); $("#pt-risk").addEventListener("change", renderP);
    renderP();
  }

  /* ---------- pickers that show one panel (context routes, install environments) */
  function panelPicker(name, panelSel, attr, hashPrefix) {
    var radios = $$('input[name="' + name + '"]');
    if (!radios.length) { return; }
    var panels = $$(panelSel);
    var show = function (v, push) {
      panels.forEach(function (p) { p.hidden = p.getAttribute(attr) !== v; });
      if (push && history.replaceState) { history.replaceState(null, "", "#" + hashPrefix + v); }
    };
    radios.forEach(function (r) { r.addEventListener("change", function () { show(r.value, true); }); });
    var fromHash = location.hash.indexOf("#" + hashPrefix) === 0 ? location.hash.slice(hashPrefix.length + 1) : null;
    var start = radios.filter(function (r) { return r.value === fromHash; })[0] || radios.filter(function (r) { return r.checked; })[0] || radios[0];
    start.checked = true;
    show(start.value, false);
  }
  panelPicker("ctx-route", ".ctx-panel", "data-route", "route-");
  panelPicker("env", ".env-panel", "data-env", "env-");

  /* ---------- install command builder */
  var builder = $("[data-builder]");
  if (builder) {
    var quote = function (p, win) {
      if (win) { return /^[A-Za-z0-9_.:\\\/-]+$/.test(p) ? p : '"' + p.replace(/"/g, "") + '"'; }
      return /^[~A-Za-z0-9_./-]+$/.test(p) ? p : "'" + p.replace(/'/g, "'\\''") + "'";
    };
    var DEFAULT_PROJ = { unix: "~/my-project", win: "$HOME\\my-project" };
    var lastOs = "unix";
    var renderB = function () {
      var os = $("#b-os").value, win = os === "win", py = win ? "python" : "python3", input = $("#b-project");
      if (os !== lastOs && input.value.trim() === DEFAULT_PROJ[lastOs]) { input.value = DEFAULT_PROJ[os]; }
      lastOs = os;
      var scope = $("#b-scope").value, proj = input.value.trim() || DEFAULT_PROJ[os], set = $("#b-set").value;
      var projArg = win && proj.indexOf("$HOME") === 0 ? '"' + proj + '"' : quote(proj, win);
      var where = "--scope " + scope + (/-project$/.test(scope) ? " --project " + projArg : "");
      var lines = {
        plan: py + " tools/install.py plan " + where + (set ? " " + set : ""),
        install: py + " tools/install.py install " + where + (set ? " " + set : "") + " --apply",
        doctor: py + " tools/doctor.py check " + where,
        uninstall: py + " tools/install.py uninstall " + where
      };
      Object.keys(lines).forEach(function (k) {
        var box = $('[data-b="' + k + '"]', builder);
        $("code", box).textContent = lines[k];
        $(".cmd-lang", box).textContent = win ? "powershell" : "bash";
      });
      input.disabled = !/-project$/.test(scope);
    };
    ["b-os", "b-scope", "b-project", "b-set"].forEach(function (i) { doc.getElementById(i).addEventListener("input", renderB); doc.getElementById(i).addEventListener("change", renderB); });
    renderB();
  }

  /* ---------- filters (claims, benchmarks) */
  function filter(box, btnAttr, itemSel, itemAttr, countSel, noun) {
    var root = $(box);
    if (!root) { return; }
    var btns = $$("[" + btnAttr + "]", root), items = $$(itemSel, root), count = $(countSel, root);
    var apply = function (v) {
      var n = 0;
      items.forEach(function (it) { var on = v === "all" || it.getAttribute(itemAttr) === v; it.hidden = !on; if (on) { n++; } });
      btns.forEach(function (b) { b.setAttribute("aria-pressed", String(b.getAttribute(btnAttr) === v)); });
      count.textContent = "Showing " + n + " of " + items.length + " " + noun;
    };
    btns.forEach(function (b) { b.addEventListener("click", function () { apply(b.getAttribute(btnAttr)); }); });
    apply("all");
  }
  filter("[data-claims]", "data-filter", ".claim", "data-status", "[data-claims-count]", "claims");
  filter("[data-bench]", "data-bfilter", ".bench", "data-bcat", "[data-bench-count]", "benchmarks");

  /* ---------- documentation: sidebar toggle and local search */
  var aside = $(".doc-aside");
  if (aside && $(".doc-side", aside)) {
    var st = el("button", { type: "button", cls: "button button-small side-toggle", "aria-expanded": "false", text: "Documentation menu" });
    aside.insertBefore(st, $(".doc-side", aside));
    st.addEventListener("click", function () {
      var o = st.getAttribute("aria-expanded") !== "true";
      st.setAttribute("aria-expanded", String(o)); aside.classList.toggle("open", o);
    });
  }
  var idx = window.TITAN_SEARCH;
  $$("[data-search]").forEach(function (box) {
    if (!idx) { return; }
    var q = $("input", box), res = $("[data-search-results]", box), status = $("[data-search-status]", box);
    var prefix = location.pathname.indexOf("/docs/") !== -1 ? "" : "docs/";
    var mark = function (text, terms) {
      var span = el("span");
      var lower = text.toLowerCase(), pos = 0;
      var hits = [];
      terms.forEach(function (t) { var i = lower.indexOf(t); if (i !== -1) { hits.push([i, i + t.length]); } });
      hits.sort(function (a, b) { return a[0] - b[0]; });
      hits.forEach(function (h) {
        if (h[0] < pos) { return; }
        span.appendChild(doc.createTextNode(text.slice(pos, h[0])));
        span.appendChild(el("mark", { text: text.slice(h[0], h[1]) }));
        pos = h[1];
      });
      span.appendChild(doc.createTextNode(text.slice(pos)));
      return span;
    };
    var run = function () {
      var raw = q.value.trim().toLowerCase();
      while (res.firstChild) { res.removeChild(res.firstChild); }
      if (raw.length < 2) { status.textContent = "Type at least two characters."; return; }
      var terms = raw.split(/\s+/).filter(Boolean);
      var scored = [];
      idx.forEach(function (r) {
        var t = (r.t + " " + r.h).toLowerCase(), x = r.x.toLowerCase(), s = 0;
        for (var i = 0; i < terms.length; i++) {
          var a = t.indexOf(terms[i]) !== -1, b = x.indexOf(terms[i]) !== -1;
          if (!a && !b) { return; }
          s += (a ? 5 : 0) + (b ? 1 : 0);
        }
        scored.push([s, r]);
      });
      scored.sort(function (a, b) { return b[0] - a[0]; });
      var top = scored.slice(0, 12);
      status.textContent = scored.length ? scored.length + " sections match" + (scored.length > 12 ? "; showing 12" : "") : "No matches. Try a shorter or different word.";
      top.forEach(function (s) {
        var r = s[1], x = r.x, i = x.toLowerCase().indexOf(terms[0]);
        var start = Math.max(0, i - 50), excerpt = (start ? "…" : "") + x.slice(start, start + 150) + (x.length > start + 150 ? "…" : "");
        res.appendChild(el("li", {}, [el("a", { href: prefix + r.u }, [el("strong", { text: r.t + (r.h ? " › " + r.h : "") }), el("span", {}, [mark(excerpt, terms)])])]));
      });
    };
    q.addEventListener("input", run);
    q.addEventListener("keydown", function (ev) {
      if (ev.key === "Enter") { var first = $("a", res); if (first) { ev.preventDefault(); first.click(); } }
    });
  });
})();
