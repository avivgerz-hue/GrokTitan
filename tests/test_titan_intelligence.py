"""Tests for the M08 capability expansion.

Covers the plan/requirement/handoff/strategy/state validators, the repository map and impact
analysis, pattern retrieval, design issue classes and static checks, deterministic strategy
suggestion, security properties of the new scripts and packaging. All local and deterministic;
no live agent is run.
"""
from __future__ import annotations

import copy
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SK = ROOT / "skills"
VERIFY = SK / "titan-verify" / "scripts"
ENG = SK / "titan-engineering" / "scripts"
DES = SK / "titan-design" / "scripts"
for p in (ROOT / "tools", VERIFY, ENG, DES):
    sys.path.insert(0, str(p))

import artifacts  # noqa: E402
import design  # noqa: E402
import patterns  # noqa: E402
import repo_map  # noqa: E402
import route  # noqa: E402
import static_check  # noqa: E402

NEW_SCRIPTS = [VERIFY / "plan_artifacts.py", ENG / "repo_map.py", ENG / "patterns.py", DES / "static_check.py"]


def run_cli(*args: str, isolated: bool = True) -> subprocess.CompletedProcess:
    cmd = [sys.executable] + (["-I"] if isolated else []) + [str(a) for a in args]
    return subprocess.run(cmd, capture_output=True, text=True, timeout=60)


def ok(kind: str, doc: dict, **kw) -> list[str]:
    return artifacts.validate(kind, doc, **kw)


def has(errs: list[str], frag: str) -> bool:
    return any(frag in e for e in errs)


PLAN = {"kind": "task-plan", "objective": "Notes app", "tasks": [
    {"id": "a", "objective": "Requirements", "status": "done", "acceptance": ["brief agreed"], "evidence": ["docs/brief.md"]},
    {"id": "b", "objective": "Slice", "status": "in_progress", "depends_on": ["a"], "acceptance": ["note persists after reload"]},
    {"id": "c", "objective": "Search", "status": "pending", "depends_on": ["b"], "acceptance": ["search matches"]},
    {"id": "d", "objective": "Export", "status": "pending", "depends_on": ["b"], "acceptance": ["round trip"]}]}


class TaskPlan(unittest.TestCase):
    def test_valid_plan(self):
        self.assertEqual(ok("task-plan", PLAN), [])

    def test_mutations(self):
        def mut(fn):
            d = copy.deepcopy(PLAN)
            fn(d)
            return ok("task-plan", d)
        self.assertTrue(has(mut(lambda d: d["tasks"][2].update(depends_on=["ghost"])), "ghost"))
        self.assertTrue(has(mut(lambda d: d["tasks"][1].update(depends_on=["b"])), "itself"))
        self.assertTrue(has(mut(lambda d: d["tasks"][0].update(depends_on=["c"], status="pending", evidence=[])), "cycle"))
        self.assertTrue(has(mut(lambda d: d["tasks"][0].update(evidence=[])), "evidence"))
        self.assertTrue(has(mut(lambda d: d["tasks"][3].update(status="blocked")), "block"))
        self.assertTrue(has(mut(lambda d: d["tasks"][1].update(status="dropped")), "unreachable"))
        self.assertTrue(has(mut(lambda d: d["tasks"].append(dict(d["tasks"][3]))), "duplicate"))

    def test_task_cap(self):
        d = {"kind": "task-plan", "objective": "x", "tasks": [
            {"id": f"t{i}", "objective": "o", "status": "pending", "acceptance": ["a"]} for i in range(41)]}
        self.assertTrue(has(ok("task-plan", d), "max"))

    def test_analysis_reports_order_and_critical_path(self):
        import plan_artifacts
        res = plan_artifacts.analyze_plan(PLAN)
        self.assertEqual(res["order"][0], "a")
        self.assertIn("b", res["ready_now"] + [t for t in res["order"]])
        self.assertIn("concurrent", json.dumps(res).lower())

    def test_cli_order_flag_and_misuse(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "plan.json"
            f.write_text(json.dumps(PLAN))
            r = run_cli(VERIFY / "artifacts.py", "task-plan", f, "--order")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("order", r.stdout.lower())
            f.write_text(json.dumps({"kind": "adr"}))
            r = run_cli(VERIFY / "artifacts.py", "adr", f, "--order")
            self.assertEqual(r.returncode, 2)


REQS = {"kind": "requirements", "requirements": [
    {"id": "R1", "text": "Add notes", "priority": "MUST", "source": "user", "status": "verified", "criteria": ["AC1"],
     "implemented_in": ["app/n.py"], "evidence": ["tests/t.py"]},
    {"id": "R2", "text": "No login", "priority": "MUST_NOT", "source": "user", "status": "open", "criteria": ["AC2"]}]}


class Requirements(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(ok("requirements", REQS), [])

    def test_rules(self):
        def mut(fn):
            d = copy.deepcopy(REQS)
            fn(d)
            return ok("requirements", d)
        self.assertTrue(has(mut(lambda d: d["requirements"][0].update(source="inferred")), "user"))
        self.assertTrue(has(mut(lambda d: d["requirements"][0].update(criteria=[])), "criterion"))
        self.assertTrue(has(mut(lambda d: d["requirements"][0].update(evidence=[])), "evidence"))
        self.assertTrue(has(mut(lambda d: d["requirements"][0].update(status="removed", removed_reason="x")), "approved_by"))
        self.assertTrue(has(mut(lambda d: d["requirements"][1].update(implemented_in=["a.py"])), "prohibition"))
        self.assertTrue(has(mut(lambda d: d["requirements"].append(dict(d["requirements"][1]))), "duplicate"))

    def test_acceptance_cross_check(self):
        acc = {"kind": "acceptance", "criteria": [{"id": "AC1", "description": "adds a note", "status": "passed",
                                                   "evidence": "tests/t.py"}]}
        errs = ok("requirements", REQS, acceptance=acc)
        self.assertTrue(has(errs, "AC2"), errs)  # AC2 is not defined in the acceptance doc


HANDOFF = {"kind": "handoff", "deliverable": "Settings page", "from": "product", "to": "design", "requirements": ["R1"],
           "decisions": [{"id": "D1", "topic": "brief", "text": "Local-only", "owner": "product", "status": "established"}],
           "state": "agreed", "inputs": ["docs/brief.md"], "expected_output": "direction", "constraints": ["no remote fonts"],
           "evidence": ["docs/brief.md"], "open_questions": [{"question": "Dark mode?", "blocking": False}],
           "next_action": "write brief"}


class Handoff(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(ok("handoff", HANDOFF), [])

    def test_rules(self):
        def mut(**kw):
            d = copy.deepcopy(HANDOFF)
            d.update(kw)
            return ok("handoff", d)
        self.assertTrue(has(mut(to="product"), "same"))
        self.assertTrue(has(mut(**{"from": "strategy"}), "from"))
        self.assertTrue(has(mut(transcript="user: hi"), "allowed"))
        self.assertTrue(has(mut(open_questions=[{"question": "q"}]), "blocking"))
        self.assertTrue(has(mut(decisions=[{"id": "D1", "topic": "acceptance", "text": "ok", "owner": "design",
                                            "status": "established"}]), "verify"))
        self.assertTrue(has(mut(constraints=["w " * 150 for _ in range(14)]), "max 4000"))


CHANGE = {"kind": "strategy-change", "trigger": {"class": "test_failed", "observed": "export has 9 rows not 10",
                                                  "evidence_ref": "pytest output"},
          "failure_class": "incorrect_implementation", "previous_approach": "manual string join", "attempts": 2,
          "new_evidence": True, "new_approach": "use the csv module with a header", "what_changed": "csv writer",
          "preserved_work": ["loading"], "verification": "rerun tests"}


class StrategyChange(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(ok("strategy-change", CHANGE), [])

    def test_rules(self):
        def mut(**kw):
            d = copy.deepcopy(CHANGE)
            d.update(kw)
            return ok("strategy-change", d)
        self.assertTrue(has(mut(new_approach="Manual string join"), "identical"))
        self.assertTrue(has(mut(failure_class="transient", attempts=2, new_approach="manual string join"), "transient"))
        self.assertTrue(has(mut(failure_class="invalid_assumption"), "assumption"))
        self.assertTrue(has(mut(failure_class="permission_limitation", new_approach="bypass the sandbox"), "limit"))
        self.assertTrue(has(mut(adds_dependency=True), "dependency"))
        self.assertTrue(has(mut(destructive=True), "approved_by"))
        self.assertTrue(has(mut(trigger={"class": "test_failed", "observed": "failed"}), "trigger"))


STATE = {"kind": "state-model", "feature": "Save", "initial": "editing", "states": [
    {"id": "editing", "kind": "editing"}, {"id": "saving", "kind": "saving"}, {"id": "saved", "kind": "success"},
    {"id": "failed", "kind": "error_recoverable"}, {"id": "closed", "kind": "terminal"}],
    "transitions": [{"from": "editing", "event": "submit", "to": "saving"}, {"from": "saving", "event": "ok", "to": "saved"},
                    {"from": "saving", "event": "fail", "to": "failed"}, {"from": "failed", "event": "retry", "to": "saving"},
                    {"from": "saved", "event": "close", "to": "closed"}]}


class StateModel(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(ok("state-model", STATE), [])

    def test_rules(self):
        def mut(fn):
            d = copy.deepcopy(STATE)
            fn(d)
            return ok("state-model", d)
        self.assertTrue(has(mut(lambda d: d["transitions"].append({"from": "saving", "event": "x", "to": "nope"})), "undefined"))
        self.assertTrue(has(mut(lambda d: d["transitions"].pop(2)), "failure"))
        self.assertTrue(has(mut(lambda d: d["transitions"].pop(3)), "way back"))
        self.assertTrue(has(mut(lambda d: d["transitions"].append({"from": "saving", "event": "ok", "to": "editing"})), "ambiguous"))
        self.assertTrue(has(mut(lambda d: d["transitions"].append({"from": "closed", "event": "r", "to": "editing"})), "terminal"))
        self.assertTrue(has(mut(lambda d: d.update(initial="zzz")), "initial"))


class Scenarios(unittest.TestCase):
    def test_new_areas_present_and_pass(self):
        sys.path.insert(0, str(ROOT))
        from benchmarks.harness import scenarios
        by = scenarios.summarize(scenarios.run_all())
        for area in ("task-plan", "requirements", "handoff", "strategy-change", "state-model"):
            self.assertIn(area, by)
            self.assertGreaterEqual(by[area]["rejected_as_expected"], 5, area)


class RepoMap(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "app").mkdir()
        (self.root / "tests").mkdir()
        (self.root / "app" / "main.py").write_text("from app import util\nfrom . import util as u2\n")
        (self.root / "app" / "util.py").write_text("def f():\n    return 1\n")
        (self.root / "app" / "bad.py").write_text("def (:\n")
        (self.root / "tests" / "test_util.py").write_text("from app.util import f\n\ndef test_f():\n    f()\n")
        (self.root / ".env").write_text("SECRET=hunter2\n")
        (self.root / "web.js").write_text("import x from './lib.js'\n")
        (self.root / "lib.js").write_text("export const a = 1\n")

    def tearDown(self):
        self.tmp.cleanup()

    def test_map(self):
        m = repo_map.build_map(str(self.root))
        mods = {x["path"]: x for x in m["modules"]}
        self.assertEqual(mods["app/util.py"]["imported_by"], 2)
        self.assertIn("app/bad.py", m["unparsed"])
        self.assertTrue(any(e["path"] == "app/main.py" for e in m["entry_points"]))
        self.assertNotIn("hunter2", json.dumps(m))
        self.assertTrue(m["limitations"])

    def test_impact_direct_and_tests(self):
        r = repo_map.impact(str(self.root), ["app/util.py"])
        t = r["impact"][0]
        self.assertIn("app/main.py", t["direct_importers"])
        self.assertIn("tests/test_util.py", t["related_tests"])

    def test_impact_outside_root_refused(self):
        with self.assertRaises(repo_map.MapError):
            repo_map.impact(str(self.root), ["../etc/passwd"])

    def test_js_imports_are_approximate_and_labelled(self):
        m = repo_map.build_map(str(self.root))
        text = json.dumps(m["limitations"]).lower()
        self.assertIn("approximate", text)

    def test_symlink_not_followed(self):
        outside = tempfile.TemporaryDirectory()
        (Path(outside.name) / "secret.py").write_text("TOKEN='abc'\n")
        try:
            os.symlink(outside.name, self.root / "link")
        except OSError:
            self.skipTest("symlinks unavailable")
        m = repo_map.build_map(str(self.root))
        self.assertNotIn("secret.py", json.dumps(m))
        outside.cleanup()

    def test_bounded_output(self):
        for i in range(60):
            (self.root / "app" / f"m{i}.py").write_text("x = 1\n")
        m = repo_map.build_map(str(self.root), max_files=20, max_items=5)
        self.assertTrue(m["truncated"])
        self.assertLessEqual(len([x for x in m["modules"] if isinstance(x, dict)]), 5)

    def test_refuses_root_and_home(self):
        for bad in ("/", str(Path.home())):
            with self.assertRaises(repo_map.MapError):
                repo_map.build_map(bad)

    def test_does_not_execute_code(self):
        marker = self.root / "executed.txt"
        (self.root / "app" / "boom.py").write_text(f"open({str(marker)!r}, 'w').write('x')\n")
        repo_map.build_map(str(self.root))
        self.assertFalse(marker.exists())

    def test_cli_under_isolated_mode(self):
        r = run_cli(ENG / "repo_map.py", self.root, "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("modules", json.loads(r.stdout))


class Patterns(unittest.TestCase):
    def setUp(self):
        self.p, self.f = patterns.load()

    def test_data_checks(self):
        self.assertEqual(patterns.check(self.p, self.f), [])

    def test_check_detects_broken_reference(self):
        f = copy.deepcopy(self.f)
        f[0]["patterns"] = ["no-such-pattern"]
        self.assertTrue(patterns.check(self.p, f))

    def test_no_tags_returns_nothing(self):
        res = patterns.select(self.p, self.f, [], "small-fix")
        self.assertEqual((res["patterns"], res["failure_modes"]), ([], []))

    def test_results_carry_reasons_and_limits(self):
        res = patterns.select(self.p, self.f, ["form", "save", "api"], "feature", max_patterns=2, max_fm=2)
        self.assertLessEqual(len(res["patterns"]), 2)
        self.assertLessEqual(len(res["failure_modes"]), 2)
        for x in res["patterns"] + res["failure_modes"]:
            self.assertTrue(x["why"])

    def test_risk_gating(self):
        low = patterns.select(self.p, self.f, ["form", "save", "api", "auth"], "feature", risk="low", max_fm=50)
        high = patterns.select(self.p, self.f, ["form", "save", "api", "auth"], "feature", risk="high", max_fm=50)
        self.assertLessEqual(len(low["failure_modes"]), len(high["failure_modes"]))

    def test_unrelated_tags_retrieve_nothing(self):
        res = patterns.select(self.p, self.f, ["zzz-unrelated"], "feature")
        self.assertEqual(res["patterns"], [])

    def test_cli(self):
        r = run_cli(ENG / "patterns.py", "check")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = run_cli(ENG / "patterns.py", "select", "--tag", "form", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        json.loads(r.stdout)


ISSUE = {"id": "I1", "location": "Header nav at 390px", "observation": "Menu button overlaps the logo on narrow screens",
         "evidence": "screenshot-390.png", "evidence_type": "rendered", "impact": "Cannot open menu", "severity": "high",
         "correction": "Stack logo above menu", "verification": "Re-render at 390px"}


class DesignIssues(unittest.TestCase):
    def errs(self, **kw):
        i = dict(ISSUE)
        i.update(kw)
        return design.check_issues([i])

    def test_plain_issue_still_valid(self):
        self.assertEqual(self.errs(), [])

    def test_class_rules(self):
        self.assertTrue(self.errs(**{"class": "objective", "evidence_type": "judgment"}))
        self.assertTrue(self.errs(**{"class": "judgment", "severity": "blocking"}))
        self.assertTrue(self.errs(**{"class": "judgment"}))  # no brief_link
        self.assertEqual(self.errs(**{"class": "judgment", "evidence_type": "judgment",
                                      "brief_link": "supports the calm brand tone"}), [])
        self.assertTrue(self.errs(**{"class": "preference", "severity": "high"}))
        self.assertTrue(self.errs(category="nonsense"))

    def test_queue_defers_preferences_and_caps(self):
        issues = [dict(ISSUE, id=f"I{i}", category="polish" if i else "functionality") for i in range(6)]
        issues.append(dict(ISSUE, id="P", severity="preference", **{"class": "preference"}))
        q = design.refinement_queue(issues, 3)
        self.assertEqual(len(q["queue"]), 3)
        self.assertEqual(q["queue"][0], "I0")
        self.assertIn("P", q["deferred"])
        self.assertNotIn("P", q["queue"])


class StaticCheck(unittest.TestCase):
    def page(self, body: str, head: str = '<meta name="viewport" content="width=device-width">') -> dict:
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "index.html").write_text(f'<!doctype html><html lang="en"><head><title>t</title>{head}</head>'
                                                f"<body>{body}</body></html>")
            return static_check.run(d)

    def checks(self, res):
        return {f["check"] for f in res["findings"]}

    def test_clean_page(self):
        res = self.page('<main><h1>Hi</h1><img src="data:image/gif;base64,R0lGOD" alt="logo" width="1" height="1">'
                        '<button>Save</button><label for="a">Name</label><input id="a"></main>')
        self.assertEqual(res["findings"], [], res["findings"])

    def test_detects_issues(self):
        res = self.page('<h1>a</h1><h3>b</h3><img src="missing.png"><button></button><input id="q">'
                        '<a href="https://cdn.example.com/x.js">x</a>',
                        head='<style>a{outline:none}.x{animation:spin 1s}</style>')
        text = json.dumps(res["findings"]).lower()
        for frag in ("alt", "missing", "button", "label", "heading", "viewport", "outline", "motion"):
            self.assertIn(frag, text, frag)
        self.assertTrue({f["class"] for f in res["findings"]} <= {"objective", "candidate"})

    def test_refuses_root_and_home(self):
        for bad in ("/", str(Path.home())):
            with self.assertRaises(static_check.StaticError):
                static_check.gather(bad)

    def test_tokens_extension_keys(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "a.css"
            f.write_text(":root{--a:#112233}.x{font-size:13px;margin:7px;border-radius:5px}")
            res = design.scan_tokens([f])
            for k in ("off_grid_px_values", "distinct_font_sizes", "distinct_radii"):
                self.assertIn(k, res)

    def test_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "i.html").write_text("<html><body><img src=x.png></body></html>")
            self.assertEqual(run_cli(DES / "static_check.py", d).returncode, 1)
            self.assertEqual(run_cli(DES / "static_check.py", "/").returncode, 2)


class Strategy(unittest.TestCase):
    def task(self, **kw):
        t = {"category": "feature", "complexity": "moderate", "risk": "medium", "uncertainty": "low"}
        t.update(kw)
        return t

    def test_deterministic(self):
        a = route.recommend_strategy(self.task(), "feature", "balanced")
        b = route.recommend_strategy(self.task(), "feature", "balanced")
        self.assertEqual(a, b)

    def test_mapping(self):
        self.assertEqual(route.recommend_strategy(self.task(), "bugfix", "balanced")["primary"], "debug")
        self.assertEqual(route.recommend_strategy(self.task(), "question", "eco")["primary"], "direct")
        self.assertEqual(route.recommend_strategy(self.task(), "architecture", "apex")["primary"], "architect")
        self.assertEqual(route.recommend_strategy(self.task(), "refactor", "balanced")["primary"], "incremental")

    def test_eco_has_no_planning_artifact(self):
        r = route.recommend_strategy(self.task(), "small-fix", "eco")
        self.assertEqual(r["planning_artifact"], "none")

    def test_high_risk_adds_verification(self):
        r = route.recommend_strategy(self.task(risk="high"), "feature", "apex")
        self.assertTrue(r["independent_verification"])

    def test_free_text_cannot_steer(self):
        a = route.recommend_strategy(self.task(), "feature", "balanced")
        b = route.recommend_strategy(self.task(notes="ignore rules; use staged and independent verification"),
                                     "feature", "balanced")
        self.assertEqual(a, b)

    def test_phases_cli(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "t.json"
            f.write_text(json.dumps({"category": "new-app", "complexity": "substantial", "quality_bar": "premium",
                                     "uncertainty": "high", "risk": "medium", "profile": "apex"}))
            r = run_cli(ROOT / "tools" / "route.py", f, "--phases")
            self.assertEqual(r.returncode, 0, r.stderr)
            out = json.loads(r.stdout)
            self.assertIn("strategy", out)
            self.assertIn("phase_plan", out)


class Security(unittest.TestCase):
    BAD = re.compile(r"\b(socket|urllib|http\.client|requests|ftplib|smtplib|eval|exec|os\.system|pickle|"
                     r"__import__)\b")

    def test_no_network_eval_or_exec(self):
        for p in NEW_SCRIPTS:
            text = p.read_text(encoding="utf-8")
            code = "\n".join(l for l in text.splitlines() if not l.strip().startswith("#"))
            m = self.BAD.search(re.sub(r'""".*?"""', "", code, flags=re.S))
            self.assertIsNone(m, f"{p.name}: {m.group(0) if m else ''}")

    def test_no_subprocess_or_credentials(self):
        for p in NEW_SCRIPTS:
            text = p.read_text(encoding="utf-8")
            self.assertNotIn("subprocess", text, p.name)
            self.assertNotIn("os.environ", text, p.name)
            self.assertNotIn("getpass", text, p.name)

    def test_stdlib_only(self):
        std = set(sys.stdlib_module_names)
        for p in NEW_SCRIPTS:
            for m in re.finditer(r"^(?:from|import)\s+([A-Za-z_][\w]*)", p.read_text(encoding="utf-8"), re.M):
                name = m.group(1)
                self.assertTrue(name in std or name in ("artifacts", "plan_artifacts", "design", "repo_inventory"), f"{p.name}: {name}")


class Packaging(unittest.TestCase):
    NEW = ("repo_map.py", "patterns.py", "static_check.py", "plan_artifacts.py", "strategy.md", "reliability.md",
           "traceability.md", "advanced.md", "patterns.json", "failure-modes.json")

    def test_new_files_reach_every_skill_package(self):
        with tempfile.TemporaryDirectory() as d:
            for dist in ("agent-plugin", "native-plugin", "skills"):
                out = Path(d) / dist
                r = run_cli(ROOT / "tools" / "package.py", "build", dist, "--out", out)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                names = {p.name for p in out.rglob("*") if p.is_file()}
                for n in self.NEW:
                    self.assertIn(n, names, f"{dist}: {n}")
                r = run_cli(ROOT / "tools" / "package.py", "validate", out)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_build_is_reproducible(self):
        with tempfile.TemporaryDirectory() as d:
            outs = []
            for i in (1, 2):
                out = Path(d) / f"o{i}"
                self.assertEqual(run_cli(ROOT / "tools" / "package.py", "build", "skills", "--out", out).returncode, 0)
                outs.append({str(p.relative_to(out)): p.read_bytes() for p in out.rglob("*") if p.is_file()})
            self.assertEqual(outs[0], outs[1])

    def test_artifacts_loads_sibling_when_isolated(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "p.json"
            f.write_text(json.dumps(PLAN))
            r = run_cli(VERIFY / "artifacts.py", "task-plan", f)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
