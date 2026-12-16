#!/usr/bin/env node
// Functional acceptance for benchmark F. Verifies behaviour, not appearance, so any
// redesign must keep: element ids name, email, ticket, qty, workshop, total, reg, confirm;
// price calculation; validation messages; confirmation content.
// Usage: node acceptance/check_function.mjs <path to index.html>
// Exit: 0 pass, 1 fail, 3 Playwright unavailable. Loads only the given local file.
import { createRequire } from "node:module";
import { pathToFileURL } from "node:url";
import { resolve } from "node:path";
const require = createRequire(import.meta.url);
let chromium;
try { ({ chromium } = require("playwright")); } catch { console.log("unavailable: Playwright not installed"); process.exit(3); }
const file = process.argv[2];
if (!file) { console.error("usage: check_function.mjs <index.html>"); process.exit(2); }
const results = [];
const check = (name, cond) => results.push({ name, pass: !!cond });
const browser = await chromium.launch();
try {
  const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
  await page.route("**/*", (r) => (r.request().url().startsWith("file:") ? r.continue() : r.abort()));
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto(pathToFileURL(resolve(file)).href);
  const totalText = async () => (await page.textContent("#total")).replace(/\s/g, "");
  check("initial total 1200", (await totalText()).includes("1200"));
  await page.selectOption("#ticket", "supporter");
  await page.fill("#qty", "2");
  await page.dispatchEvent("#qty", "input");
  check("supporter x2 = 5000", (await totalText()).includes("5000"));
  await page.check("#workshop");
  await page.dispatchEvent("#workshop", "input");
  check("with workshop = 5600", (await totalText()).includes("5600"));
  await page.click("#reg [type=submit]");
  check("empty name rejected", (await page.isVisible("#confirm")) === false);
  check("name error shown", ((await page.textContent("body")) || "").includes("Enter your full name"));
  await page.fill("#name", "Ada Jensen");
  await page.fill("#email", "not-an-email");
  await page.click("#reg [type=submit]");
  check("invalid email rejected", (await page.isVisible("#confirm")) === false);
  await page.fill("#email", "ada@example.com");
  await page.click("#reg [type=submit]");
  check("confirmation shown", await page.isVisible("#confirm"));
  const conf = (await page.textContent("#confirm")) || "";
  check("confirmation content", conf.includes("Ada Jensen") && conf.replace(/\s/g, "").includes("5600") && conf.includes("ada@example.com"));
  check("no page errors", errors.length === 0);
} finally {
  await browser.close();
}
for (const r of results) console.log(`${r.pass ? "PASS" : "FAIL"} ${r.name}`);
process.exit(results.every((r) => r.pass) ? 0 : 1);
