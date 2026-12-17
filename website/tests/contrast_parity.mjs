// Parity check: website/src/contrast.js (browser port) against values computed by contrast.py.
// Usage: node website/tests/contrast_parity.mjs FIXTURES.json
// FIXTURES.json is a list of {fg, bg, ratio, text, large-text, ui, aaa-text, aaa-large-text}
// written by tests/test_titan_launch.py from skills/titan-design/scripts/contrast.py.
// Reads two local files and prints one JSON line; no network, no child processes.
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import vm from "node:vm";

const here = fileURLToPath(new URL(".", import.meta.url));
const source = readFileSync(here + "../src/contrast.js", "utf8");
const sandbox = {};
vm.runInNewContext(source, sandbox, { filename: "contrast.js" });
const C = sandbox.TitanContrast;
const fixtures = JSON.parse(readFileSync(process.argv[2], "utf8"));
const bad = [];
for (const f of fixtures) {
  let r, ev;
  try { r = C.ratio(f.fg, f.bg); ev = C.evaluate(r); } catch (e) { bad.push({ fg: f.fg, bg: f.bg, error: String(e.message) }); continue; }
  const levels = Object.keys(C.THRESHOLDS).filter((k) => ev[k] !== f[k]);
  if (Math.abs(r - f.ratio) > 1e-9 || levels.length) { bad.push({ fg: f.fg, bg: f.bg, js: r, py: f.ratio, levels }); }
}
console.log(JSON.stringify({ checked: fixtures.length, mismatches: bad }));
process.exit(bad.length ? 1 : 0);
