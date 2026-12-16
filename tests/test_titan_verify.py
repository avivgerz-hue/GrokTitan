"""Tests for the shared artifact validator (skills/titan-verify/scripts/artifacts.py).

The validator checks structure and consistency only. These tests pin the evidence
contract: a missing result never counts as passed, a failed required check can't be
'verified', mocks can't satisfy a live-required criterion, and acceptance criteria
can't disappear or weaken silently.
"""
from __future__ import annotations

import copy
import io
import json
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "titan-verify" / "scripts"))
import artifacts as av  # noqa: E402

ARTIFACT_RE = re.compile(r"<!-- artifact: ([a-z-]+) -->\s*```json\n(.*?)```", re.S)


def templates():
    """Every documented artifact example, as (kind, path, doc)."""
    out = []
    for md in sorted(ROOT.glob("skills/*/references/*.md")):
        for kind, body in ARTIFACT_RE.findall(md.read_text(encoding="utf-8")):
            out.append((kind, md.relative_to(ROOT).as_posix(), json.loads(body)))
    return out


def crit(cid="AC1", **kw):
    c = {"id": cid, "requirement": "Export writes one row per order", "given": "3 orders",
         "when": "the user runs export", "then": "the CSV has 3 data rows", "level": "required",
         "gate": "functional", "method": "unit test"}
    c.update(kw)
    return c


def ev(cid="AC1", status="passed", etype="command", **kw):
    e = {"criterion": cid, "method": "python3 -m unittest tests.test_export", "observed": "Ran 3 tests, OK",
         "evidence_type": etype, "evidence_ref": "python3 -m unittest tests.test_export", "status": status}
    e.update(kw)
    return e


def evidence_doc(criteria, items, status="completed_verified", **kw):
    d = {"kind": "evidence", "task": "csv export", "criteria": criteria, "evidence": items,
         "claimed_status": status}
    d.update(kw)
    return d


class Templates(unittest.TestCase):
    def test_every_kind_has_a_documented_template(self):
        kinds = {k for k, _, _ in templates()}
        self.assertEqual(kinds, {"acceptance", "evidence", "adr", "debug", "research", "product-brief"})

    def test_templates_validate(self):
        for kind, where, doc in templates():
            with self.subTest(where=where):
                self.assertEqual(av.validate(kind, doc), [])

    def test_each_kind_documented_once(self):
        kinds = [k for k, _, _ in templates()]
        self.assertEqual(len(kinds), len(set(kinds)), "one source of truth per artifact format")


class EvidenceContract(unittest.TestCase):
    def test_valid_verified(self):
        self.assertEqual(av.validate_evidence(evidence_doc([crit()], [ev()])), [])

    def test_missing_evidence_is_not_run_not_passed(self):
        doc = evidence_doc([crit()], [])
        self.assertEqual(av.summarize(doc), {"AC1": "not_run"})
        self.assertTrue(any("not verified" in e for e in av.validate_evidence(doc)))

    def test_failed_required_check_blocks_completion(self):
        for status in ("completed_verified", "completed_limited_verification"):
            doc = evidence_doc([crit()], [ev(), ev(status="failed", observed="1 failure")], status,
                               limitations=["x"])
            self.assertEqual(av.summarize(doc)["AC1"], "failed")
            self.assertTrue(any("failed" in e for e in av.validate_evidence(doc)), status)

    def test_failed_status_is_accepted_when_honest(self):
        doc = evidence_doc([crit()], [ev(status="failed", observed="1 failure")], "failed",
                           limitations=["export drops the last row"])
        self.assertEqual(av.validate_evidence(doc), [])

    def test_unverified_results_need_limited_status(self):
        for r in ("not_run", "unsupported", "blocked", "inconclusive"):
            items = [ev(status=r, observed="", limitations=["no runner available"])]
            doc = evidence_doc([crit()], items)
            self.assertTrue(av.validate_evidence(doc), r)
            ok = evidence_doc([crit()], items, "completed_limited_verification", limitations=["AC1 not run"])
            self.assertEqual(av.validate_evidence(ok), [], r)

    def test_limited_needs_limitations_and_something_unverified(self):
        doc = evidence_doc([crit()], [ev()], "completed_limited_verification", limitations=["none"])
        self.assertTrue(any("every required criterion passed" in e for e in av.validate_evidence(doc)))
        doc = evidence_doc([crit()], [], "completed_limited_verification")
        self.assertTrue(any("needs limitations" in e for e in av.validate_evidence(doc)))

    def test_verified_needs_a_required_criterion(self):
        doc = evidence_doc([crit(level="recommended")], [])
        self.assertTrue(any("no criterion is required" in e for e in av.validate_evidence(doc)))

    def test_recommended_criteria_do_not_block(self):
        doc = evidence_doc([crit(), crit("AC2", level="recommended")], [ev()])
        self.assertEqual(av.validate_evidence(doc), [])

    def test_pass_needs_observation_and_reference(self):
        doc = evidence_doc([crit()], [ev(evidence_ref="")])
        self.assertTrue(any("evidence_ref" in e for e in av.validate_evidence(doc)))

    def test_wrong_evidence_type_cannot_pass_gate(self):
        doc = evidence_doc([crit(gate="regression")], [ev(etype="judgment")])
        self.assertTrue(any("cannot pass a regression" in e for e in av.validate_evidence(doc)))
        doc = evidence_doc([crit(gate="performance")], [ev(etype="judgment")])
        self.assertTrue(any("cannot pass a performance" in e for e in av.validate_evidence(doc)))

    def test_mock_does_not_satisfy_live_requirement(self):
        c = crit(gate="integration", live_required=True)
        doc = evidence_doc([c], [ev(etype="mock")])
        self.assertEqual(av.summarize(doc)["AC1"], "inconclusive")
        self.assertTrue(any("not verified" in e for e in av.validate_evidence(doc)))
        live = evidence_doc([c], [ev(etype="mock"), ev(etype="live")])
        self.assertEqual(av.validate_evidence(live), [])

    def test_inconclusive_item_prevents_pass(self):
        doc = evidence_doc([crit()], [ev(), ev(status="inconclusive", observed="flaky: 1 of 3 runs failed")])
        self.assertEqual(av.summarize(doc)["AC1"], "inconclusive")

    def test_invalid_statuses_and_unknown_criteria(self):
        doc = evidence_doc([crit()], [ev(status="mostly_passed"), ev(cid="AC9")], "done")
        errs = " ".join(av.validate_evidence(doc))
        for needle in ("claimed_status", "status must be one of", "unknown criterion"):
            self.assertIn(needle, errs)

    def test_malformed_input(self):
        for bad in (None, [], "x", {"kind": "adr"}, evidence_doc([crit()], "not a list")):
            self.assertTrue(av.validate("evidence", bad), bad)

    def test_secrets_and_transcripts_rejected(self):
        doc = evidence_doc([crit()], [ev(observed="token ghp_" + "a" * 36)])
        self.assertTrue(any("secret" in e.lower() for e in av.validate_evidence(doc)))
        doc = evidence_doc([crit()], [ev()], transcript="...")
        self.assertTrue(av.validate_evidence(doc))

    def test_commands_in_records_are_never_executed(self):
        sentinel = Path(tempfile.gettempdir()) / "groktitan-should-not-exist"
        cmd = f"touch {sentinel}"
        doc = evidence_doc([crit()], [ev(method=cmd, evidence_ref=cmd)])
        av.validate_evidence(doc)
        self.assertFalse(sentinel.exists())


class AcceptanceContract(unittest.TestCase):
    def doc(self, criteria, changes=None):
        d = {"kind": "acceptance", "task": "csv export", "criteria": criteria}
        if changes is not None:
            d["changes"] = changes
        return d

    def test_valid(self):
        self.assertEqual(av.validate_acceptance(self.doc([crit()])), [])

    def test_vague_outcome_rejected(self):
        self.assertTrue(any("observable outcome" in e for e in av.validate_acceptance(self.doc([crit(then="the export looks great")]))))

    def test_needs_a_required_criterion(self):
        self.assertTrue(any("must be required" in e for e in av.validate_acceptance(self.doc([crit(level="recommended")]))))

    def test_duplicate_ids_and_bad_gate(self):
        self.assertTrue(any("duplicate id" in e for e in av.validate_acceptance(self.doc([crit(), crit()]))))
        self.assertTrue(any("gate must be one of" in e for e in av.validate_acceptance(self.doc([crit(gate="vibes")]))))

    def test_silent_removal_and_weakening_detected(self):
        old = self.doc([crit(), crit("AC2", gate="integration", live_required=True)])
        removed = self.doc([crit()])
        self.assertTrue(any("removed" in e for e in av.validate("acceptance", removed, old)))
        weakened = self.doc([crit(level="recommended"), crit("AC2", gate="integration")])
        self.assertEqual(len([e for e in av.validate("acceptance", weakened, old) if "weakened" in e]), 2)
        changed = self.doc([crit(then="the CSV has 2 data rows"), old["criteria"][1]])
        self.assertTrue(any("expected outcome" in e for e in av.validate("acceptance", changed, old)))

    def test_logged_and_approved_changes_pass(self):
        old = self.doc([crit(), crit("AC2")])
        new = self.doc([crit()], [{"criterion": "AC2", "change": "removed", "reason": "feature cut from this release",
                                   "approved_by": "user"}])
        self.assertEqual(av.validate("acceptance", new, old), [])
        unapproved = self.doc([crit()], [{"criterion": "AC2", "change": "removed", "reason": "feature cut from this release"}])
        self.assertTrue(any("approved_by" in e for e in av.validate("acceptance", unapproved, old)))


class OtherArtifacts(unittest.TestCase):
    def template(self, kind):
        return copy.deepcopy(next(d for k, _, d in templates() if k == kind))

    def test_debug_confirmed_cause_needs_reproduction(self):
        d = self.template("debug")
        self.assertEqual(d["cause"]["classification"], "confirmed_root_cause")
        d["reproduction"]["reproduced"] = False
        self.assertTrue(any("reproduced" in e for e in av.validate_debug(d)))

    def test_debug_uncertain_classes_need_remaining_uncertainty(self):
        for cls in ("probable_cause", "unverified_hypothesis", "workaround"):
            d = self.template("debug")
            d["cause"]["classification"] = cls
            self.assertTrue(av.validate_debug(d), cls)
            d["remaining_uncertainty"] = "Not reproduced on the customer's locale settings"
            self.assertEqual(av.validate_debug(d), [], cls)

    def test_debug_repeated_failed_strategy_rejected(self):
        d = self.template("debug")
        failed = {"approach": "Round each line with round()", "result": "failed"}
        same = {"approach": "round each line with ROUND()!", "result": "failed"}
        d["attempts"] = [failed, same] + d["attempts"]
        self.assertTrue(any("repeats failed attempt 0" in e for e in av.validate_debug(d)))

    def test_adr_needs_real_alternatives(self):
        d = self.template("adr")
        d["alternatives"] = d["alternatives"][:1]
        self.assertTrue(any("at least two options" in e for e in av.validate_adr(d)))

    def test_research_high_confidence_needs_primary_source(self):
        d = self.template("research")
        d["claims"][0].update(source_type="community", confidence="high")
        self.assertTrue(any("community sources cannot alone" in e for e in av.validate_research(d)))

    def test_product_brief_needs_essential_scope(self):
        d = self.template("product-brief")
        for cap in d["capabilities"]:
            cap["priority"] = "optional"
        self.assertTrue(any("must be essential" in e for e in av.validate_product_brief(d)))


class Cli(unittest.TestCase):
    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = av.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_exit_codes(self):
        with tempfile.TemporaryDirectory() as d:
            good = Path(d) / "g.json"
            good.write_text(json.dumps(evidence_doc([crit()], [ev()])), encoding="utf-8")
            bad = Path(d) / "b.json"
            bad.write_text(json.dumps(evidence_doc([crit()], [])), encoding="utf-8")
            broken = Path(d) / "x.json"
            broken.write_text("{", encoding="utf-8")
            self.assertEqual(self.run_cli("evidence", str(good))[0], 0)
            code, out, _ = self.run_cli("evidence", str(bad), "--json")
            self.assertEqual(code, 1)
            self.assertEqual(json.loads(out)["criteria_results"], {"AC1": "not_run"})
            self.assertEqual(self.run_cli("evidence", str(broken))[0], 2)
            self.assertEqual(self.run_cli("evidence", str(Path(d) / "missing.json"))[0], 2)
            self.assertEqual(self.run_cli("nonsense", str(good))[0], 2)


if __name__ == "__main__":
    unittest.main()
