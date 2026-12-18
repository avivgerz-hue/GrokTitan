#!/usr/bin/env node
// Titan Design layout probe: optional rendered diagnostics for LOCAL pages.
//
// Loads a local HTML file or a localhost URL in headless Chromium (Playwright),
// at one or more viewports, and reports measurable layout facts:
//   - horizontal page overflow and the outermost elements causing it
//     (elements inside scroll/clip containers are treated as intentional)
//   - broken images and images without an alt attribute
//   - interactive elements without a determinable accessible name
//   - interactive targets smaller than 24x24 CSS px (candidates, WCAG 2.5.8)
//   - text rendered below 12px (candidates)
//   - console errors and uncaught page errors
//
// Safety: only file:// paths and http(s)://localhost|127.0.0.1|[::1] are accepted;
// every request to any other host is aborted. Nothing is written to disk.
// Accessible-name detection is an approximation, not an accessibility audit.
//
// Usage: node scripts/layout_probe.mjs <file-or-localhost-url> [--viewports 390x844,1440x900] [--wait 300]
// Exit codes: 0 no defects found, 1 defects found, 2 usage error, 3 Playwright unavailable.

import { createRequire } from "node:module";
import { pathToFileURL } from "node:url";
import { existsSync } from "node:fs";
import { resolve } from "node:path";

const require = createRequire(import.meta.url);
const LOCAL_HOSTS = new Set(["localhost", "127.0.0.1", "[::1]", "::1"]);

function usage(msg) {
  if (msg) console.error(`error: ${msg}`);
  console.error("usage: node layout_probe.mjs <file-or-localhost-url> [--viewports 390x844,1440x900] [--wait ms]");
  process.exit(2);
}

function parseArgs(argv) {
  const args = { target: null, viewports: "390x844,1440x900", wait: 300 };
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === "--viewports") args.viewports = argv[++i];
    else if (argv[i] === "--wait") args.wait = Number(argv[++i]);
    else if (argv[i] === "--help" || argv[i] === "-h") usage(null);
    else if (argv[i].startsWith("--")) usage(`unknown option ${argv[i]}`);
    else if (!args.target) args.target = argv[i];
    else usage(`unexpected argument ${argv[i]}`);
  }
  if (!args.target) usage("missing target");
  const viewports = String(args.viewports).split(",").map((v) => {
    const m = /^(\d{2,4})x(\d{2,4})$/.exec(v.trim());
    if (!m) usage(`bad viewport '${v}'`);
    return { width: Number(m[1]), height: Number(m[2]) };
  });
  if (!Number.isFinite(args.wait) || args.wait < 0 || args.wait > 10000) usage("--wait must be 0-10000");
  return { ...args, viewports };
}

export function resolveTarget(target) {
  if (/^https?:\/\//i.test(target)) {
    const url = new URL(target);
    if (!LOCAL_HOSTS.has(url.hostname)) throw new Error(`refusing non-local host '${url.hostname}'`);
    return url.href;
  }
  if (/^file:\/\//i.test(target)) return target;
  if (/^[a-z][a-z0-9+.-]*:/i.test(target)) throw new Error(`unsupported scheme in '${target}'`);
  const path = resolve(target);
  if (!existsSync(path)) throw new Error(`file not found: ${path}`);
  return pathToFileURL(path).href;
}

function isAllowedRequest(url) {
  try {
    const u = new URL(url);
    if (u.protocol === "file:" || u.protocol === "data:" || u.protocol === "blob:" || u.protocol === "about:") return true;
    return (u.protocol === "http:" || u.protocol === "https:") && LOCAL_HOSTS.has(u.hostname);
  } catch {
    return false;
  }
}

// Runs in the page. Must be self-contained.
function collect() {
  const vw = document.documentElement.clientWidth;
  const vh = window.innerHeight;
  const doc = document.documentElement;
  const describe = (el) => {
    let s = el.tagName.toLowerCase();
    if (el.id) s += `#${el.id}`;
    const cls = (el.getAttribute("class") || "").trim().split(/\s+/).filter(Boolean).slice(0, 2);
    if (cls.length) s += "." + cls.join(".");
    return s;
  };
  const visible = (el) => {
    const cs = getComputedStyle(el);
    if (cs.display === "none" || cs.visibility === "hidden" || Number(cs.opacity) === 0) return false;
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  };
  const inScrollContainer = (el) => {
    for (let p = el.parentElement; p && p !== document.body && p !== doc; p = p.parentElement) {
      const ox = getComputedStyle(p).overflowX;
      if (ox === "auto" || ox === "scroll" || ox === "hidden" || ox === "clip") return true;
    }
    return false;
  };

  const overflowing = [];
  for (const el of document.body.querySelectorAll("*")) {
    if (!visible(el) || inScrollContainer(el)) continue;
    if (getComputedStyle(el).position === "fixed" && el.getBoundingClientRect().left >= vw) continue;
    const r = el.getBoundingClientRect();
    const right = Math.round(r.right + window.scrollX - vw);
    const left = Math.round(-(r.left + window.scrollX));
    if (right > 1 || left > 1) {
      if (overflowing.some((o) => o.el.contains(el))) continue;
      overflowing.push({ el, overflowRight: Math.max(0, right), overflowLeft: Math.max(0, left) });
    }
  }

  const nameOf = (el) => {
    const aria = el.getAttribute("aria-label");
    if (aria && aria.trim()) return aria.trim();
    const by = el.getAttribute("aria-labelledby");
    if (by) {
      const t = by.split(/\s+/).map((id) => document.getElementById(id)?.textContent || "").join(" ").trim();
      if (t) return t;
    }
    if (el.id) {
      const lab = document.querySelector(`label[for="${CSS.escape(el.id)}"]`);
      if (lab && lab.textContent.trim()) return lab.textContent.trim();
    }
    const wrap = el.closest("label");
    if (wrap && wrap.textContent.trim()) return wrap.textContent.trim();
    if (el.tagName === "INPUT" && ["submit", "button", "reset"].includes(el.type) && el.value) return el.value;
    if (el.tagName === "INPUT" && el.type === "image" && el.alt) return el.alt;
    const text = (el.innerText || el.textContent || "").trim();
    if (text && !["INPUT", "SELECT", "TEXTAREA"].includes(el.tagName)) return text;
    const img = el.querySelector && el.querySelector("img[alt]:not([alt=''])");
    if (img) return img.alt;
    const svgTitle = el.querySelector && el.querySelector("svg title");
    if (svgTitle && svgTitle.textContent.trim()) return svgTitle.textContent.trim();
    const title = el.getAttribute("title");
    if (title && title.trim()) return title.trim();
    return "";
  };

  const interactive = "button, a[href], input:not([type=hidden]), select, textarea, [role=button], [role=link], [role=tab], [role=checkbox], [role=switch]";
  const unnamed = [];
  const smallTargets = [];
  for (const el of document.querySelectorAll(interactive)) {
    if (!visible(el)) continue;
    if (!nameOf(el)) unnamed.push({ element: describe(el), placeholderOnly: !!el.getAttribute("placeholder") });
    const r = el.getBoundingClientRect();
    const inlineLink = el.tagName === "A" && el.closest("p, li, td, dd, blockquote") && getComputedStyle(el).display === "inline";
    if (!inlineLink && (r.width < 24 || r.height < 24)) {
      smallTargets.push({ element: describe(el), width: Math.round(r.width), height: Math.round(r.height) });
    }
  }

  const brokenImages = [];
  const missingAlt = [];
  for (const img of document.images) {
    if (img.getAttribute("src") !== null && img.complete && img.naturalWidth === 0) brokenImages.push({ element: describe(img), src: img.getAttribute("src") });
    if (!img.hasAttribute("alt")) missingAlt.push({ element: describe(img) });
  }

  const smallText = [];
  for (const el of document.body.querySelectorAll("*")) {
    if (smallText.length >= 20) break;
    const hasText = [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
    if (!hasText || !visible(el)) continue;
    const size = parseFloat(getComputedStyle(el).fontSize);
    if (size < 12) smallText.push({ element: describe(el), fontSizePx: size });
  }

  return {
    viewport: { width: vw, height: vh },
    document: { scrollWidth: doc.scrollWidth, scrollHeight: doc.scrollHeight },
    pageOverflowX: Math.max(0, doc.scrollWidth - vw),
    overflowingElements: overflowing.slice(0, 20).map((o) => ({ element: describe(o.el), overflowRight: o.overflowRight, overflowLeft: o.overflowLeft })),
    brokenImages,
    imagesMissingAlt: missingAlt,
    unnamedControls: unnamed,
    smallTargetCandidates: smallTargets.slice(0, 30),
    smallTextCandidates: smallText,
  };
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  let url;
  try {
    url = resolveTarget(args.target);
  } catch (e) {
    usage(e.message);
  }
  let chromium;
  try {
    ({ chromium } = require("playwright"));
  } catch {
    console.log(JSON.stringify({ status: "unavailable", reason: "Playwright is not installed; layout probe skipped. Use source-level checks and report visual inspection as not done." }));
    process.exit(3);
  }
  let browser;
  try {
    browser = await chromium.launch();
  } catch (e) {
    console.log(JSON.stringify({ status: "unavailable", reason: `Browser could not start: ${String(e.message).split("\n")[0]}` }));
    process.exit(3);
  }
  const results = [];
  try {
    for (const vp of args.viewports) {
      const context = await browser.newContext({ viewport: vp, deviceScaleFactor: 1, javaScriptEnabled: true, serviceWorkers: "block" });
      const page = await context.newPage();
      const consoleErrors = [];
      const blocked = [];
      page.on("console", (m) => { if (m.type() === "error") consoleErrors.push(m.text().slice(0, 300)); });
      page.on("pageerror", (e) => consoleErrors.push(`pageerror: ${String(e.message).slice(0, 300)}`));
      await page.route("**/*", (route) => {
        const u = route.request().url();
        if (isAllowedRequest(u)) return route.continue();
        blocked.push(u.slice(0, 200));
        return route.abort();
      });
      await page.goto(url, { waitUntil: "load", timeout: 30000 });
      await page.waitForTimeout(args.wait);
      const facts = await page.evaluate(collect);
      results.push({ ...facts, consoleErrors, blockedExternalRequests: blocked });
      await context.close();
    }
  } finally {
    await browser.close();
  }
  const defects = results.some((r) => r.pageOverflowX > 0 || r.brokenImages.length || r.unnamedControls.length || r.consoleErrors.length);
  console.log(JSON.stringify({
    status: "ok",
    target: url,
    results,
    note: "Measured facts plus candidates. Accessible-name detection is approximate; small targets/text are candidates for review, not verdicts. Not an accessibility audit.",
  }, null, 2));
  process.exit(defects ? 1 : 0);
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  main().catch((e) => {
    console.error(`error: ${e.message}`);
    process.exit(2);
  });
}
