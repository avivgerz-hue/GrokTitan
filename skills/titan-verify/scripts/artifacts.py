#!/usr/bin/env python3
"""Validate GrokTitan's shared structured artifacts.

One validator for the compact JSON artifacts that capabilities exchange:

    acceptance     acceptance contract (criteria only; before implementation)
    evidence       the same file with evidence and a claimed completion status
    adr            architecture decision record          (titan-engineering)
    debug          structured debugging record           (titan-engineering)
    research       research evidence record              (titan-research)
    product-brief  product brief                         (titan-product)
    task-plan      dependency-aware task plan             (titan-core; optional)
    requirements   requirement traceability               (titan-verify, titan-product)
    handoff        compact capability hand-off            (titan-core)
    strategy-change  recorded change of approach          (titan-core, titan-flux)
    state-model    states and transitions of a feature    (titan-engineering)
    (the last five live in plan_artifacts.py; see docs/capability-handoffs.md and friends)

It checks *structure and consistency only*: required fields, allowed values,
and rules such as "a missing result is never a pass" or "a failed required
criterion forbids a completed status". It cannot tell whether evidence is
genuine. It never executes commands found in a record, makes no network calls
and writes nothing.

Usage:
    python3 artifacts.py KIND FILE [--baseline OLD_FILE] [--acceptance FILE] [--order] [--json]
    (--baseline: acceptance/evidence only; reports criteria removed or weakened
     since OLD_FILE without an entry in "changes". --acceptance: requirements only;
     cross-checks criteria ids and evidence results. --order: task-plan only; prints
     dependency order, ready tasks and independent groups, which authorise nothing.)
Exit code: 0 valid, 1 invalid, 2 unreadable input or usage error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

COMPLETION = ("completed_verified", "completed_limited_verification", "partial", "blocked", "failed")
RESULTS = ("passed", "failed", "not_run", "unsupported", "blocked", "inconclusive")
UNVERIFIED = ("not_run", "unsupported", "blocked", "inconclusive")
LEVELS = ("required", "recommended")
GATES = ("functional", "regression", "build", "type", "design", "accessibility", "security",
         "integration", "data", "performance")
EVIDENCE_TYPES = ("command", "observation", "measurement", "artifact", "source", "mock", "live", "judgment")
# Which kinds of evidence can establish a pass for each gate.
GATE_EVIDENCE = {
    "functional": {"command", "observation", "artifact", "mock", "live"},
    "regression": {"command"},
    "build": {"command"},
    "type": {"command"},
    "design": {"observation", "artifact", "measurement", "judgment"},
    "accessibility": {"command", "observation", "measurement", "source"},
    "security": {"source", "command"},
    "integration": {"mock", "live", "command"},
    "data": {"command", "observation", "measurement"},
    "performance": {"measurement"},
}
CRITERION_FIELDS = {"id", "requirement", "given", "when", "then", "level", "gate", "method", "live_required"}
EVIDENCE_FIELDS = {"criterion", "check", "method", "expected", "observed", "evidence_type", "evidence_ref",
                   "status", "limitations"}
CHANGE_FIELDS = {"criterion", "change", "reason", "approved_by"}
CHANGE_KINDS = ("added", "removed", "weakened", "clarified")
# One identifier rule for criteria, requirements, tasks and decisions (plan_artifacts.py reuses it).
ID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_.-]{0,39}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
VAGUE_RE = re.compile(r"\b(amazing|beautiful|great|nice|good|better|best|modern|premium|robust|seamless|"
                      r"intuitive|user-friendly|works well|properly|correctly)\b", re.I)

FORBIDDEN_KEY_RE = re.compile(
    r"prompt|transcript|messages|reasoning|chain_of_thought|conversation|password|passwd|secret|"
    r"credential|api_?key|(^|_)token$|bearer|cookie|session_?id|e_?mail", re.I)
SECRET_PATTERNS = [
    re.compile(r"\bsk-[A-Za-z0-9_-]{16,}"),
    re.compile(r"\bxai-[A-Za-z0-9_-]{16,}"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(r"\bxox[abposr]-[A-Za-z0-9-]{10,}"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"),
    re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"),
    re.compile(r"\b(Bearer|Basic)\s+[A-Za-z0-9._~+/=-]{16,}", re.I),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.(com|org|net|io|ai|dev|co|edu|gov|me|app)\b", re.I),
]


# ------------------------------------------------------------------ helpers
def _text(v) -> str:
    return v.strip() if isinstance(v, str) else ""


def _strlist(v) -> bool:
    return isinstance(v, list) and all(isinstance(x, str) and x.strip() for x in v)


def _walk(obj, path="$"):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield f"{path}.{k}", k, v
            yield from _walk(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _walk(v, f"{path}[{i}]")


def privacy_errors(doc) -> list[str]:
    """Records stay minimal: no prompts, transcripts, reasoning, secrets or personal data."""
    errs = []
    for path, key, val in _walk(doc):
        if isinstance(key, str) and FORBIDDEN_KEY_RE.search(key):
            errs.append(f"{path}: field '{key}' is not allowed (no prompts, transcripts, reasoning or secrets)")
        if isinstance(val, str) and any(p.search(val) for p in SECRET_PATTERNS):
            errs.append(f"{path}: value looks like a secret or personal data; remove it")
    return errs


def _fields(obj: dict, required: set[str], allowed: set[str], where: str) -> list[str]:
    errs = []
    missing = sorted(f for f in required if f not in obj)
    if missing:
        errs.append(f"{where}: missing {missing}")
    extra = sorted(set(obj) - allowed)
    if extra:
        errs.append(f"{where}: unknown fields {extra}")
    return errs


def _object(doc, kind: str) -> list[str]:
    if not isinstance(doc, dict):
        return [f"{kind} must be a JSON object"]
    if doc.get("kind") not in (None, kind):
        return [f"kind is '{doc.get('kind')}', expected '{kind}'"]
    return []


# ------------------------------------------------------------------ acceptance contract
def check_criteria(criteria) -> tuple[list[str], dict[str, dict]]:
    if not isinstance(criteria, list) or not criteria:
        return ["criteria must be a non-empty list"], {}
    errs, by_id = [], {}
    for i, c in enumerate(criteria):
        where = f"criteria[{i}]"
        if not isinstance(c, dict):
            errs.append(f"{where}: must be an object")
            continue
        errs += _fields(c, {"id", "requirement", "then", "level", "gate", "method"}, CRITERION_FIELDS, where)
        cid = c.get("id")
        if not isinstance(cid, str) or not ID_RE.match(cid):
            errs.append(f"{where}: id must be short, e.g. 'AC1'")
        elif cid in by_id:
            errs.append(f"{where}: duplicate id '{cid}'")
        else:
            by_id[cid] = c
        if c.get("level") not in LEVELS:
            errs.append(f"{where}: level must be one of {LEVELS}")
        if c.get("gate") not in GATES:
            errs.append(f"{where}: gate must be one of {GATES}")
        for f in ("requirement", "then", "method"):
            if f in c and not _text(c.get(f)):
                errs.append(f"{where}: {f} must be non-empty text")
        then = _text(c.get("then"))
        if then and (len(then.split()) < 4 or (VAGUE_RE.search(then) and len(then.split()) < 10)):
            errs.append(f"{where}: 'then' must be an observable outcome, not an impression ('{then[:40]}')")
        if "live_required" in c and not isinstance(c["live_required"], bool):
            errs.append(f"{where}: live_required must be true or false")
        if c.get("live_required") and c.get("gate") != "integration":
            errs.append(f"{where}: live_required applies to integration criteria only")
    return errs, by_id


def check_changes(changes) -> list[str]:
    if changes is None:
        return []
    if not isinstance(changes, list):
        return ["changes must be a list"]
    errs = []
    for i, ch in enumerate(changes):
        where = f"changes[{i}]"
        if not isinstance(ch, dict):
            errs.append(f"{where}: must be an object")
            continue
        errs += _fields(ch, {"criterion", "change", "reason"}, CHANGE_FIELDS, where)
        if ch.get("change") not in CHANGE_KINDS:
            errs.append(f"{where}: change must be one of {CHANGE_KINDS}")
        if len(_text(ch.get("reason")).split()) < 3:
            errs.append(f"{where}: a change needs a real reason")
        if ch.get("change") in ("removed", "weakened") and not _text(ch.get("approved_by")):
            errs.append(f"{where}: removing or weakening a criterion needs approved_by (e.g. 'user')")
    return errs


def compare_baseline(old: dict, new: dict) -> list[str]:
    """Criteria may not disappear or weaken silently between versions of a contract."""
    old_c = {c.get("id"): c for c in old.get("criteria", []) if isinstance(c, dict)}
    new_c = {c.get("id"): c for c in new.get("criteria", []) if isinstance(c, dict)}
    logged = {(ch.get("criterion"), ch.get("change")) for ch in new.get("changes", []) or [] if isinstance(ch, dict)}
    errs = []
    for cid, oc in old_c.items():
        if cid not in new_c:
            if (cid, "removed") not in logged:
                errs.append(f"criterion '{cid}' was removed without a 'removed' entry in changes")
            continue
        nc = new_c[cid]
        weaker = (oc.get("level") == "required" and nc.get("level") != "required") or \
                 (oc.get("live_required") is True and nc.get("live_required") is not True)
        if weaker and (cid, "weakened") not in logged:
            errs.append(f"criterion '{cid}' was weakened without a 'weakened' entry in changes")
        if _text(oc.get("then")) != _text(nc.get("then")) and not ({(cid, "weakened"), (cid, "clarified")} & logged):
            errs.append(f"criterion '{cid}' changed its expected outcome without an entry in changes")
    return errs


def validate_acceptance(doc) -> list[str]:
    errs = _object(doc, "acceptance")
    if errs:
        return errs
    errs = privacy_errors(doc)
    cerrs, _ = check_criteria(doc.get("criteria"))
    errs += cerrs + check_changes(doc.get("changes"))
    if not any(isinstance(c, dict) and c.get("level") == "required" for c in doc.get("criteria") or []):
        errs.append("at least one criterion must be required")
    return errs


# ------------------------------------------------------------------ evidence
def criterion_result(c: dict, items: list[dict]) -> str:
    """Derive one result per criterion. No evidence means not_run, never passed."""
    if not items:
        return "not_run"
    results = [e.get("status") for e in items]
    if "failed" in results:
        return "failed"
    usable = [e for e in items if e.get("status") == "passed"
              and e.get("evidence_type") in GATE_EVIDENCE.get(c.get("gate"), set())]
    if c.get("live_required"):
        usable = [e for e in usable if e.get("evidence_type") == "live"]
    if usable and "inconclusive" not in results:
        return "passed"
    for r in ("inconclusive", "blocked", "unsupported", "not_run"):
        if r in results:
            return r
    return "inconclusive"  # only passes that cannot establish this gate (e.g. mocks for a live criterion)


def validate_evidence(doc) -> list[str]:
    errs = _object(doc, "evidence")
    if errs:
        return errs
    errs = privacy_errors(doc)
    cerrs, criteria = check_criteria(doc.get("criteria"))
    errs += cerrs + check_changes(doc.get("changes"))
    status = doc.get("claimed_status")
    if status not in COMPLETION:
        errs.append(f"claimed_status must be one of {COMPLETION}")
    items = doc.get("evidence")
    if not isinstance(items, list):
        return errs + ["evidence must be a list (it may be empty)"]
    per: dict[str, list[dict]] = {cid: [] for cid in criteria}
    for i, e in enumerate(items):
        where = f"evidence[{i}]"
        if not isinstance(e, dict):
            errs.append(f"{where}: must be an object")
            continue
        errs += _fields(e, {"criterion", "method", "observed", "evidence_type", "status"}, EVIDENCE_FIELDS, where)
        if e.get("criterion") not in criteria:
            errs.append(f"{where}: unknown criterion '{e.get('criterion')}'")
        else:
            per[e["criterion"]].append(e)
        if e.get("status") not in RESULTS:
            errs.append(f"{where}: status must be one of {RESULTS}")
        if e.get("evidence_type") not in EVIDENCE_TYPES:
            errs.append(f"{where}: evidence_type must be one of {EVIDENCE_TYPES}")
        if e.get("status") == "passed":
            if not _text(e.get("observed")) or not _text(e.get("evidence_ref")):
                errs.append(f"{where}: a pass needs the actual observation and an evidence_ref (command, file, URL)")
            crit = criteria.get(e.get("criterion"), {})
            if crit and e.get("evidence_type") not in GATE_EVIDENCE.get(crit.get("gate"), set()):
                errs.append(f"{where}: {e.get('evidence_type')} evidence cannot pass a {crit.get('gate')} criterion")
        if e.get("status") in UNVERIFIED + ("failed",) and not (_strlist(e.get("limitations")) or _text(e.get("observed"))):
            errs.append(f"{where}: a {e.get('status')} result needs what was observed or why it did not run")
        if "limitations" in e and not isinstance(e["limitations"], list):
            errs.append(f"{where}: limitations must be a list of strings")

    results = {cid: criterion_result(c, per.get(cid, [])) for cid, c in criteria.items()}
    required = {cid: r for cid, r in results.items() if criteria[cid].get("level") == "required"}
    failed = sorted(c for c, r in required.items() if r == "failed")
    unverified = sorted(c for c, r in required.items() if r in UNVERIFIED)
    limits = _strlist(doc.get("limitations")) and bool(doc.get("limitations"))
    if status in ("completed_verified", "completed_limited_verification") and failed:
        errs.append(f"claimed {status}, but required criteria failed: {failed}")
    if status == "completed_verified" and unverified:
        errs.append(f"claimed completed_verified, but required criteria are not verified: "
                    f"{ {c: required[c] for c in unverified} }; use completed_limited_verification")
    if status == "completed_verified" and not required:
        errs.append("claimed completed_verified, but no criterion is required; mark what must hold as required")
    if status == "completed_limited_verification" and not unverified:
        errs.append("claimed completed_limited_verification, but every required criterion passed; "
                    "use completed_verified or name what was not verified")
    if status == "completed_limited_verification" and not limits:
        errs.append("completed_limited_verification needs limitations naming what was not verified")
    if status in ("partial", "blocked", "failed") and not (limits or _strlist(doc.get("follow_ups"))):
        errs.append(f"{status} needs limitations or follow_ups saying what remains")
    if "limitations" in doc and not isinstance(doc["limitations"], list):
        errs.append("limitations must be a list of strings")
    return errs


def summarize(doc: dict) -> dict:
    """Per-criterion results, for reports. Assumes a structurally valid document."""
    _, criteria = check_criteria(doc.get("criteria"))
    per: dict[str, list[dict]] = {cid: [] for cid in criteria}
    for e in doc.get("evidence", []):
        if isinstance(e, dict) and e.get("criterion") in per:
            per[e["criterion"]].append(e)
    return {cid: criterion_result(c, per[cid]) for cid, c in criteria.items()}


# ------------------------------------------------------------------ architecture decision
ADR_FIELDS = {"kind", "id", "title", "status", "problem", "constraints", "alternatives", "decision", "rationale",
              "tradeoffs", "reversibility", "verification", "supersedes"}
ADR_STATUSES = ("proposed", "accepted", "superseded")
REVERSIBILITY = ("easy", "moderate", "hard")


def validate_adr(doc) -> list[str]:
    errs = _object(doc, "adr")
    if errs:
        return errs
    errs = privacy_errors(doc)
    errs += _fields(doc, {"title", "status", "problem", "constraints", "alternatives", "decision", "rationale",
                          "tradeoffs", "reversibility", "verification"}, ADR_FIELDS, "adr")
    if doc.get("status") not in ADR_STATUSES:
        errs.append(f"status must be one of {ADR_STATUSES}")
    for f in ("title", "problem", "decision", "rationale"):
        if f in doc and not _text(doc.get(f)):
            errs.append(f"{f} must be non-empty text")
    for f in ("constraints", "tradeoffs", "verification"):
        if f in doc and not (_strlist(doc[f]) and doc[f]):
            errs.append(f"{f} must be a non-empty list of strings")
    alts = doc.get("alternatives")
    if not isinstance(alts, list) or len(alts) < 2:
        errs.append("alternatives needs at least two options, including the simplest one that could work")
    else:
        for i, a in enumerate(alts):
            if not (isinstance(a, dict) and _text(a.get("option")) and _text(a.get("assessment"))):
                errs.append(f"alternatives[{i}]: needs 'option' and 'assessment'")
        names = [_text(a.get("option")).lower() for a in alts if isinstance(a, dict)]
        if _text(doc.get("decision")) and not any(n and n in _text(doc.get("decision")).lower() for n in names):
            errs.append("decision must name one of the alternatives' options")
    rev = doc.get("reversibility")
    if not (isinstance(rev, dict) and rev.get("level") in REVERSIBILITY and _text(rev.get("how"))):
        errs.append(f"reversibility needs 'level' {REVERSIBILITY} and 'how' to undo it")
    return errs


# ------------------------------------------------------------------ debugging record
DEBUG_FIELDS = {"kind", "symptom", "expected", "actual", "reproduction", "hypotheses", "attempts", "cause", "fix",
                "verification", "remaining_uncertainty"}
CAUSE_CLASSES = ("confirmed_root_cause", "probable_cause", "unverified_hypothesis", "workaround")
HYP_STATUSES = ("open", "supported", "refuted", "confirmed")


def _norm(text: str) -> str:
    return re.sub(r"\W+", " ", text.lower()).strip()


def validate_debug(doc) -> list[str]:
    errs = _object(doc, "debug")
    if errs:
        return errs
    errs = privacy_errors(doc)
    errs += _fields(doc, {"symptom", "expected", "actual", "reproduction", "hypotheses", "cause", "verification"},
                    DEBUG_FIELDS, "debug")
    for f in ("symptom", "expected", "actual"):
        if f in doc and not _text(doc.get(f)):
            errs.append(f"{f} must be non-empty text")
    rep = doc.get("reproduction")
    if not (isinstance(rep, dict) and isinstance(rep.get("reproduced"), bool) and _text(rep.get("steps"))):
        errs.append("reproduction needs 'steps' and 'reproduced' (true/false)")
        rep = {}
    hyps = doc.get("hypotheses")
    if not isinstance(hyps, list) or not hyps:
        errs.append("hypotheses must be a non-empty list")
        hyps = []
    confirmed = []
    for i, h in enumerate(hyps):
        where = f"hypotheses[{i}]"
        if not (isinstance(h, dict) and _text(h.get("statement"))):
            errs.append(f"{where}: needs a statement")
            continue
        if h.get("status") not in HYP_STATUSES:
            errs.append(f"{where}: status must be one of {HYP_STATUSES}")
        if h.get("status") in ("supported", "refuted", "confirmed") and not _text(h.get("evidence")):
            errs.append(f"{where}: a {h.get('status')} hypothesis needs the evidence that decided it")
        if h.get("status") == "confirmed":
            confirmed.append(h)
    attempts = doc.get("attempts", [])
    if not isinstance(attempts, list):
        errs.append("attempts must be a list")
        attempts = []
    seen: dict[str, int] = {}
    for i, a in enumerate(attempts):
        if not (isinstance(a, dict) and _text(a.get("approach")) and a.get("result") in ("failed", "succeeded")):
            errs.append(f"attempts[{i}]: needs 'approach' and 'result' (failed/succeeded)")
            continue
        key = _norm(a["approach"])
        if key in seen and attempts[seen[key]].get("result") == "failed":
            errs.append(f"attempts[{i}]: repeats failed attempt {seen[key]} unchanged; "
                        "try a materially different hypothesis or report a blocker")
        seen.setdefault(key, i)
    failures = sum(1 for a in attempts if isinstance(a, dict) and a.get("result") == "failed")
    cause = doc.get("cause")
    if not (isinstance(cause, dict) and cause.get("classification") in CAUSE_CLASSES and _text(cause.get("statement"))):
        errs.append(f"cause needs 'classification' {CAUSE_CLASSES} and 'statement'")
        cause = {}
    ver = doc.get("verification")
    if not (isinstance(ver, dict) and isinstance(ver.get("original_failure_resolved"), bool)):
        errs.append("verification needs 'original_failure_resolved' (true/false) and 'checks'")
        ver = {}
    elif not _strlist(ver.get("checks", [])):
        errs.append("verification.checks must be a list of strings")
    cls = cause.get("classification")
    if cls == "confirmed_root_cause":
        if not rep.get("reproduced"):
            errs.append("a confirmed root cause needs a reproduced failure; use probable_cause")
        if not confirmed:
            errs.append("a confirmed root cause needs a confirmed hypothesis with evidence")
        if not ver.get("original_failure_resolved"):
            errs.append("a confirmed root cause needs the original failure verified as resolved")
    if cls == "workaround" and not _text(doc.get("remaining_uncertainty")):
        errs.append("a workaround must state what remains unexplained (remaining_uncertainty)")
    if cls in ("probable_cause", "unverified_hypothesis") and not _text(doc.get("remaining_uncertainty")):
        errs.append(f"a {cls} must state the remaining uncertainty")
    if failures >= 3 and not _text(doc.get("remaining_uncertainty")) and cls != "confirmed_root_cause":
        errs.append("three or more failed attempts: report the blocker and remaining uncertainty")
    return errs


# ------------------------------------------------------------------ research record
RESEARCH_FIELDS = {"kind", "question", "claims", "conclusion", "open_questions"}
CLAIM_FIELDS = {"claim", "source", "source_type", "version", "checked", "evidence", "confidence",
                "contradictions", "limitations"}
SOURCE_TYPES = ("official-docs", "official-repo", "release-notes", "maintainer", "installed-source",
                "reference", "community", "unverified", "assumption")
PRIMARY = ("official-docs", "official-repo", "release-notes", "maintainer", "installed-source")
CONFIDENCE = ("high", "medium", "low")


def validate_research(doc) -> list[str]:
    errs = _object(doc, "research")
    if errs:
        return errs
    errs = privacy_errors(doc)
    errs += _fields(doc, {"question", "claims"}, RESEARCH_FIELDS, "research")
    if "question" in doc and not _text(doc.get("question")):
        errs.append("question must be non-empty text")
    claims = doc.get("claims")
    if not isinstance(claims, list) or not claims:
        return errs + ["claims must be a non-empty list"]
    for i, c in enumerate(claims):
        where = f"claims[{i}]"
        if not isinstance(c, dict):
            errs.append(f"{where}: must be an object")
            continue
        errs += _fields(c, {"claim", "source_type", "confidence"}, CLAIM_FIELDS, where)
        st, conf = c.get("source_type"), c.get("confidence")
        if st not in SOURCE_TYPES:
            errs.append(f"{where}: source_type must be one of {SOURCE_TYPES}")
        if conf not in CONFIDENCE:
            errs.append(f"{where}: confidence must be one of {CONFIDENCE}")
        if st != "assumption":
            if not _text(c.get("source")):
                errs.append(f"{where}: name the source (URL, file path or package@version)")
            if not (isinstance(c.get("checked"), str) and DATE_RE.match(c["checked"])):
                errs.append(f"{where}: checked must be the date you read the source (YYYY-MM-DD)")
        if conf == "high" and st not in PRIMARY:
            errs.append(f"{where}: high confidence needs a primary source ({', '.join(PRIMARY)})")
        if conf == "high" and _strlist(c.get("contradictions")) and c.get("contradictions"):
            errs.append(f"{where}: a claim with unresolved contradictions cannot be high confidence")
        if st in ("unverified", "assumption") and conf != "low":
            errs.append(f"{where}: {st} claims are low confidence")
        if st == "community" and conf == "high":
            errs.append(f"{where}: community sources cannot alone give high confidence")
        if st in PRIMARY and conf == "high" and not _text(c.get("version")) and st != "maintainer":
            errs.append(f"{where}: give the version the source describes (or 'unversioned')")
        for f in ("contradictions", "limitations"):
            if f in c and not isinstance(c[f], list):
                errs.append(f"{where}: {f} must be a list")
    errs += _cross_claim_errors(claims)
    return errs


def _cross_claim_errors(claims: list) -> list[str]:
    """One source cannot carry two versions or two read-dates inside one record (a structural consistency rule)."""
    seen: dict[str, dict] = {}
    errs = []
    for i, c in enumerate(claims):
        if not (isinstance(c, dict) and _text(c.get("source"))):
            continue
        key = c["source"].strip()
        prev = seen.setdefault(key, {"i": i, "version": c.get("version"), "checked": c.get("checked")})
        if prev["i"] == i:
            continue
        if _text(prev["version"]) and _text(c.get("version")) and prev["version"] != c["version"]:
            errs.append(f"claims[{i}]: source '{key}' is cited with version {c['version']} but claims[{prev['i']}] "
                        f"says {prev['version']}; cite the section or URL for each version")
        if isinstance(prev["checked"], str) and isinstance(c.get("checked"), str) and prev["checked"] != c["checked"]:
            errs.append(f"claims[{i}]: source '{key}' has checked date {c['checked']} but claims[{prev['i']}] "
                        f"has {prev['checked']}; record one reading date per source")
    return errs


# ------------------------------------------------------------------ product brief
BRIEF_FIELDS = {"kind", "problem", "audience", "audience_basis", "research_source", "primary_outcome",
                "core_journey", "capabilities", "constraints", "non_goals", "acceptance", "uncertainties"}
PRIORITIES = ("essential", "important", "optional", "out_of_scope")
AUDIENCE_BASIS = ("stated_by_user", "assumed", "research")


def validate_product_brief(doc) -> list[str]:
    errs = _object(doc, "product-brief")
    if errs:
        return errs
    errs = privacy_errors(doc)
    errs += _fields(doc, {"problem", "audience", "audience_basis", "primary_outcome", "core_journey",
                          "capabilities", "non_goals", "acceptance"}, BRIEF_FIELDS, "product-brief")
    for f in ("problem", "audience", "primary_outcome"):
        if f in doc and not _text(doc.get(f)):
            errs.append(f"{f} must be non-empty text")
    basis = doc.get("audience_basis")
    if basis not in AUDIENCE_BASIS:
        errs.append(f"audience_basis must be one of {AUDIENCE_BASIS} (never present assumptions as research)")
    if basis == "research" and not _text(doc.get("research_source")):
        errs.append("audience_basis 'research' needs research_source naming the actual study or data")
    journey = doc.get("core_journey")
    if not (_strlist(journey) and len(journey) >= 2):
        errs.append("core_journey needs at least two concrete steps, start to outcome")
    caps = doc.get("capabilities")
    if not isinstance(caps, list) or not caps:
        errs.append("capabilities must be a non-empty list")
        caps = []
    for i, c in enumerate(caps):
        if not (isinstance(c, dict) and _text(c.get("name")) and c.get("priority") in PRIORITIES):
            errs.append(f"capabilities[{i}]: needs 'name' and 'priority' {PRIORITIES}")
    if caps and not any(isinstance(c, dict) and c.get("priority") == "essential" for c in caps):
        errs.append("at least one capability must be essential")
    for f in ("non_goals", "acceptance", "constraints", "uncertainties"):
        if f in doc and not _strlist(doc[f]):
            errs.append(f"{f} must be a list of strings")
    if _strlist(doc.get("acceptance")) and not doc["acceptance"]:
        errs.append("acceptance must list at least one observable criterion")
    return errs


VALIDATORS = {
    "acceptance": validate_acceptance,
    "evidence": validate_evidence,
    "adr": validate_adr,
    "debug": validate_debug,
    "research": validate_research,
    "product-brief": validate_product_brief,
}


def _load_sibling(name: str):
    """Import a module that sits next to this script by explicit path (works under `python -I`)."""
    import importlib.util
    path = Path(__file__).resolve().parent / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


plan_artifacts = _load_sibling("plan_artifacts")  # plan, requirements, handoff, change and state kinds
plan_artifacts.bind(sys.modules[__name__])
VALIDATORS.update(plan_artifacts.EXTRA_VALIDATORS)
VALIDATORS["evidence-freshness"] = _load_sibling("freshness").validate_manifest  # see freshness.py


def validate(kind: str, doc, baseline=None, acceptance=None) -> list[str]:
    if kind == "requirements":
        errs = plan_artifacts.validate_requirements(doc, acceptance)
        return errs
    errs = VALIDATORS[kind](doc)
    if baseline is not None and kind in ("acceptance", "evidence") and isinstance(doc, dict):
        if not isinstance(baseline, dict):
            errs.append("baseline must be a JSON object")
        else:
            errs += compare_baseline(baseline, doc)
    return errs


def _read(path: str):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate GrokTitan structured artifacts (structure only).")
    parser.add_argument("kind", choices=sorted(VALIDATORS))
    parser.add_argument("file")
    parser.add_argument("--baseline", help="earlier version of an acceptance/evidence file")
    parser.add_argument("--acceptance", help="acceptance or evidence file to cross-check (requirements only)")
    parser.add_argument("--order", action="store_true", help="task-plan only: print order and independent groups")
    parser.add_argument("--json", action="store_true")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    try:
        doc = _read(args.file)
        base = _read(args.baseline) if args.baseline else None
        acc = _read(args.acceptance) if args.acceptance else None
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        print(f"error: cannot read input: {exc}", file=sys.stderr)
        return 2
    if (args.order and args.kind != "task-plan") or (args.acceptance and args.kind != "requirements"):
        print("error: --order is for task-plan and --acceptance is for requirements", file=sys.stderr)
        return 2
    errs = validate(args.kind, doc, base, acc)
    out = {"kind": args.kind, "valid": not errs, "errors": errs,
           "note": "Structural check only; it does not prove the evidence is genuine."}
    if args.kind == "evidence" and isinstance(doc, dict) and isinstance(doc.get("criteria"), list):
        try:
            out["criteria_results"] = summarize(doc)
        except (AttributeError, TypeError):
            pass
    if not errs and isinstance(doc, dict):
        if args.kind == "task-plan" and args.order:
            out["analysis"] = plan_artifacts.analyze_plan(doc)
        elif args.kind == "requirements":
            out["trace"] = plan_artifacts.trace_summary(doc)
        elif args.kind == "state-model":
            out["summary"] = plan_artifacts.state_summary(doc)
    if args.json:
        print(json.dumps(out, indent=2))
    else:
        print(("OK " if not errs else "INVALID ") + f"{args.kind}: {args.file}")
        for e in errs:
            print(f"  - {e}")
        if "criteria_results" in out:
            print("  criteria: " + ", ".join(f"{k}={v}" for k, v in out["criteria_results"].items()))
        if "analysis" in out:
            a = out["analysis"]
            print("  order: " + " -> ".join(a["order"]))
            print("  levels: " + " | ".join(", ".join(g) for g in a["levels"]))
            print("  ready now: " + (", ".join(a["ready_now"]) or "none"))
            print(f"  {a['note']}")
        if "trace" in out:
            print(f"  status counts: {out['trace']['by_status']}; MUST not yet verified: {out['trace']['must_not_yet_verified']}")
        print(f"  ({out['note']})")
    return 0 if not errs else 1


if __name__ == "__main__":
    sys.exit(main())
