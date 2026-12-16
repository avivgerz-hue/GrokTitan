#!/usr/bin/env node
// Reproducible visual capture for LOCAL fixture pages (benchmark protocol, optional).
//
// Takes screenshots of a local HTML file or a localhost URL at fixed viewports and writes
// capture-manifest.json describing exactly how they were taken, so two arms can be
// captured the same way. It never contacts a remote host (all other requests are aborted),
// never reads browser profiles or sessions, and never downloads anything. If Playwright or
// a browser is not installed it exits 3 and no visual inspection should be claimed.
//
// Usage: node capture.mjs <file-or-localhost-url> --out DIR [--viewports 390x844,768x1024,1440x900]
//        [--scale 1] [--scheme light|dark] [--states states.json] [--wait 300]
// states.json: [{"name":"error","actions":[{"click":"#submit"},{"fill":["#email","bad"]}]}]
// Exit codes: 0 captured, 2 usage error, 3 Playwright unavailable, 4 capture failed.

import { createRequire } from "node:module";
import { pathToFileURL } from "node:url";
import { existsSync, mkdirSync, readFileSync, writeFileSync, statSync } from "node:fs";
import { createHash } from "node:crypto";
import { resolve, join } from "node:path";

const require = createRequire(import.meta.url);
const LOCAL_HOSTS = new Set(["localhost", "127.0.0.1", "[::1]", "::1"]);

function usage(msg) {
  if (msg) console.error(`error: ${msg}`);
  console.error("usage: node capture.mjs <file-or-localhost-url> --out DIR [--viewports WxH,...] [--scale N] [--scheme light|dark] [--states FILE] [--wait ms]");
  process.exit(2);
}

function parse(argv) {
  const a = { target: null, out: null, viewports: "390x844,768x1024,1440x900", scale: 1, scheme: "light", states: null, wait: 300 };
  for (let i = 0; i < argv.length; i++) {
    const k = argv[i];
    if (k === "--out") a.out = argv[++i];
    else if (k === "--viewports") a.viewports = argv[++i];
    else if (k === "--scale") a.scale = Number(argv[++i]);
    else if (k === "--scheme") a.scheme = argv[++i];
    else if (k === "--states") a.states = argv[++i];
    else if (k === "--wait") a.wait = Number(argv[++i]);
    else if (k === "-h" || k === "--help") usage(null);
    else if (k.startsWith("--")) usage(`unknown option ${k}`);
    else if (!a.target) a.target = k;
    else usage(`unexpected argument ${k}`);
  }
  if (!a.target || !a.out) usage("target and --out are required");
  if (!["light", "dark"].includes(a.scheme)) usage("--scheme must be light or dark");
  if (!(a.scale >= 1 && a.scale <= 3)) usage("--scale must be 1-3");
  if (!(a.wait >= 0 && a.wait <= 10000)) usage("--wait must be 0-10000");
  a.viewportList = String(a.viewports).split(",").map((v) => {
    const m = /^(\d{2,4})x(\d{2,4})$/.exec(v.trim());
    if (!m) usage(`bad viewport '${v}'`);
    return { width: Number(m[1]), height: Number(m[2]) };
  });
  return a;
}

export function resolveTarget(target) {
  if (/^https?:\/\//i.test(target)) {
    const url = new URL(target);
    if (!LOCAL_HOSTS.has(url.hostname)) throw new Error(`refusing non-local host '${url.hostname}'`);
    return { href: url.href, file: null };
  }
  const p = resolve(target.replace(/^file:\/\//, ""));
  if (!existsSync(p)) throw new Error(`no such file: ${p}`);
  return { href: pathToFileURL(p).href, file: p };
}

const sha = (buf) => createHash("sha256").update(buf).digest("hex");
// Freeze animation and transitions and hide the caret so repeated captures are comparable.
const FREEZE_CSS = "*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important;scroll-behavior:auto!important}";

async function main() {
  const a = parse(process.argv.slice(2));
  let target;
  try { target = resolveTarget(a.target); } catch (e) { usage(e.message); }
  let chromium, playwrightVersion = "unknown";
  try {
    ({ chromium } = require("playwright"));
    try { playwrightVersion = require("playwright/package.json").version; } catch { /* optional */ }
  } catch {
    console.error("unavailable: Playwright is not installed; no screenshots taken (do not claim visual inspection).");
    process.exit(3);
  }
  const states = a.states ? JSON.parse(readFileSync(a.states, "utf8")) : [{ name: "initial", actions: [] }];
  mkdirSync(a.out, { recursive: true });
  let browser;
  try { browser = await chromium.launch(); } catch (e) {
    console.error(`unavailable: browser could not start (${String(e.message).split("\n")[0]})`);
    process.exit(3);
  }
  const files = [];
  const blocked = new Set();
  try {
    for (const vp of a.viewportList) {
      const ctx = await browser.newContext({ viewport: vp, deviceScaleFactor: a.scale, colorScheme: a.scheme, reducedMotion: "reduce" });
      for (const st of states) {
        const page = await ctx.newPage();
        await page.route("**/*", (route) => {
          const u = new URL(route.request().url());
          if (u.protocol === "file:" || u.protocol === "data:" || u.protocol === "blob:" || u.protocol === "about:" || LOCAL_HOSTS.has(u.hostname)) return route.continue();
          blocked.add(u.hostname); return route.abort();
        });
        await page.goto(target.href, { waitUntil: "load" });
        await page.addStyleTag({ content: FREEZE_CSS });
        for (const act of st.actions || []) {
          if (act.click) await page.click(act.click);
          else if (act.fill) await page.fill(act.fill[0], String(act.fill[1]));
          else if (act.press) await page.keyboard.press(act.press);
          else throw new Error(`unsupported action ${JSON.stringify(act)}`);
        }
        await page.waitForTimeout(a.wait);
        const name = `${st.name}-${vp.width}x${vp.height}.png`;
        await page.screenshot({ path: join(a.out, name), fullPage: true });
        files.push({ file: name, state: st.name, viewport: `${vp.width}x${vp.height}`, sha256: sha(readFileSync(join(a.out, name))) });
        await page.close();
      }
      await ctx.close();
    }
    const manifest = {
      schema: "groktitan-capture/1",
      target: target.file ? "local file" : target.href,
      fixture_sha256: target.file ? sha(readFileSync(target.file)) : null,
      fixture_bytes: target.file ? statSync(target.file).size : null,
      browser: { name: "chromium", version: browser.version(), playwright: playwrightVersion },
      viewports: a.viewportList.map((v) => `${v.width}x${v.height}`),
      device_scale_factor: a.scale, color_scheme: a.scheme, reduced_motion: "reduce",
      animations: "disabled by injected CSS (animation, transition)",
      fonts: "system fonts; availability differs between machines, so compare arms on one machine only",
      states: states.map((s) => s.name), blocked_external_hosts: [...blocked].sort(), screenshots: files,
      note: "Screenshots are not committed by default. A capture is evidence of rendering only for this fixture, this browser and this machine.",
    };
    writeFileSync(join(a.out, "capture-manifest.json"), JSON.stringify(manifest, null, 1) + "\n");
    console.log(`captured ${files.length} screenshots to ${a.out}`);
  } catch (e) {
    console.error(`capture failed: ${e.message}`);
    process.exitCode = 4;
  } finally {
    await browser.close();
  }
}
main();
