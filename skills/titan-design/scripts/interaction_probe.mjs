#!/usr/bin/env node
// Titan Design interaction probe: checks EXPLICIT expectations about what a control does, on a LOCAL page.
//
// A button that exists, is named, and has an event handler can still do nothing useful, and static checks cannot
// tell. This probe does not guess: you (or the task) state what should happen, it performs the actions in a
// headless browser and reports whether the stated result appeared. It cannot find a defect nobody wrote an
// expectation for, and passing proves only the stated expectations.
//
// Spec (JSON file), steps run in order:
//   {"steps": [
//     {"action": "fill",  "selector": "#email", "value": "reader@example.test"},
//     {"action": "click", "selector": "button[type=submit]"},
//     {"action": "expect", "selector": "#status", "textContains": "Subscribed"},
//     {"action": "expect", "selector": ".error", "exists": false},
//     {"action": "expect", "selector": "li", "count": 3},
//     {"action": "expect", "selector": "#panel", "attr": "hidden", "equals": null}
//   ]}
//
// Safety: same as the layout probe. Only file:// paths and http(s)://localhost|127.0.0.1|[::1] pages; every other
// request is aborted. At most 50 steps, selectors and values are bounded, nothing is written to disk, the page's
// own scripts run in the browser's page sandbox (this is not a security sandbox for untrusted pages).
//
// Usage: node interaction_probe.mjs <file-or-localhost-url> <spec.json>
// Exit codes: 0 every expectation met, 1 an expectation failed, 2 usage or spec error, 3 Playwright unavailable.

import { createRequire } from "node:module";
import { pathToFileURL } from "node:url";
import { existsSync, readFileSync, statSync } from "node:fs";
import { resolve } from "node:path";

const require = createRequire(import.meta.url);
const LOCAL_HOSTS = new Set(["localhost", "127.0.0.1", "[::1]", "::1"]);
const ACTIONS = new Set(["fill", "click", "expect"]);
const EXPECT_KEYS = ["exists", "textContains", "count", "attr"];
const MAX_STEPS = 50, MAX_TEXT = 500;

function usage(msg) {
  if (msg) console.error(`error: ${msg}`);
  console.error("usage: node interaction_probe.mjs <file-or-localhost-url> <spec.json>");
  process.exit(2);
}

export function validateSpec(spec) {
  const errs = [];
  if (!spec || typeof spec !== "object" || !Array.isArray(spec.steps) || spec.steps.length === 0) return ["spec needs a non-empty steps array"];
  if (spec.steps.length > MAX_STEPS) errs.push(`more than ${MAX_STEPS} steps`);
  spec.steps.forEach((s, i) => {
    const at = `step ${i + 1}`;
    if (!s || typeof s !== "object" || !ACTIONS.has(s.action)) return errs.push(`${at}: action must be one of fill, click, expect`);
    if (typeof s.selector !== "string" || !s.selector || s.selector.length > MAX_TEXT) errs.push(`${at}: selector must be a short string`);
    if (s.action === "fill" && (typeof s.value !== "string" || s.value.length > MAX_TEXT)) errs.push(`${at}: fill needs a short string value`);
    if (s.action === "expect") {
      const given = EXPECT_KEYS.filter((k) => k in s);
      if (given.length !== 1) errs.push(`${at}: expect needs exactly one of ${EXPECT_KEYS.join(", ")}`);
      if ("exists" in s && typeof s.exists !== "boolean") errs.push(`${at}: exists must be true or false`);
      if ("count" in s && !Number.isInteger(s.count)) errs.push(`${at}: count must be an integer`);
      if ("textContains" in s && (typeof s.textContains !== "string" || !s.textContains)) errs.push(`${at}: textContains must be a non-empty string`);
      if ("attr" in s && (typeof s.attr !== "string" || !("equals" in s))) errs.push(`${at}: attr needs a name and equals (null means the attribute is absent)`);
    }
  });
  return errs;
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
    if (["file:", "data:", "blob:", "about:"].includes(u.protocol)) return true;
    return (u.protocol === "http:" || u.protocol === "https:") && LOCAL_HOSTS.has(u.hostname);
  } catch {
    return false;
  }
}

async function runStep(page, s) {
  const loc = page.locator(s.selector);
  if (s.action === "fill") { await loc.first().fill(s.value, { timeout: 5000 }); return null; }
  if (s.action === "click") { await loc.first().click({ timeout: 5000 }); await page.waitForTimeout(100); return null; }
  if ("exists" in s) { const n = await loc.count(); return (n > 0) === s.exists ? null : `expected ${s.selector} ${s.exists ? "to exist" : "to be absent"} (found ${n})`; }
  if ("count" in s) { const n = await loc.count(); return n === s.count ? null : `expected ${s.count} of ${s.selector}, found ${n}`; }
  if ("textContains" in s) {
    if ((await loc.count()) === 0) return `no element matches ${s.selector}`;
    const t = (await loc.first().innerText({ timeout: 5000 })).slice(0, 2000);
    return t.includes(s.textContains) ? null : `${s.selector} text did not contain the expected text`;
  }
  if ((await loc.count()) === 0) return `no element matches ${s.selector}`;
  const v = await loc.first().getAttribute(s.attr);
  return v === s.equals ? null : `${s.selector} attribute ${s.attr} was not the expected value`;
}

async function main() {
  const [target, specPath, ...rest] = process.argv.slice(2);
  if (!target || !specPath || rest.length) usage("expected a page and a spec file");
  let spec;
  try {
    if (statSync(specPath).size > 64 * 1024) usage("spec file is larger than 64 KiB");
    spec = JSON.parse(readFileSync(specPath, "utf8"));
  } catch (e) { usage(`cannot read the spec: ${e.message}`); }
  const bad = validateSpec(spec);
  if (bad.length) usage(bad.join("; "));
  let url;
  try { url = resolveTarget(target); } catch (e) { usage(e.message); }
  let chromium;
  try { ({ chromium } = require("playwright")); } catch {
    console.log(JSON.stringify({ status: "unavailable", reason: "Playwright is not installed; interaction probe skipped. Report the interaction as not verified." }));
    process.exit(3);
  }
  let browser;
  try { browser = await chromium.launch(); } catch (e) {
    console.log(JSON.stringify({ status: "unavailable", reason: `Browser could not start: ${String(e.message).split("\n")[0]}` }));
    process.exit(3);
  }
  const results = [];
  try {
    const context = await browser.newContext({ viewport: { width: 1280, height: 800 }, serviceWorkers: "block" });
    const page = await context.newPage();
    await page.route("**/*", (route) => (isAllowedRequest(route.request().url()) ? route.continue() : route.abort()));
    await page.goto(url, { waitUntil: "load", timeout: 30000 });
    for (const [i, s] of spec.steps.entries()) {
      let problem;
      try { problem = await runStep(page, s); } catch (e) { problem = `${s.action} ${s.selector}: ${String(e.message).split("\n")[0].slice(0, 200)}`; }
      results.push({ step: i + 1, action: s.action, selector: s.selector, passed: problem === null, problem });
      if (problem !== null && s.action !== "expect") break;   // a failed action makes later steps meaningless
    }
    await context.close();
  } finally { await browser.close(); }
  const passed = results.length === spec.steps.length && results.every((r) => r.passed);
  console.log(JSON.stringify({ status: "ok", target: url, passed, results,
    note: "Only the stated expectations were checked. Passing does not show the rest of the page works." }, null, 2));
  process.exit(passed ? 0 : 1);
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  main().catch((e) => { console.error(`error: ${e.message}`); process.exit(2); });
}
