"""Structured plan, requirement, handoff, recovery and state artifacts.

These validators are registered into `artifacts.py` (one CLI for every GrokTitan
record, see ADR-018). They check *structure and internal consistency only*:
required fields, allowed values, graph rules, and statements such as "a task
marked done needs evidence and finished prerequisites". They cannot show that
a plan is wise, that evidence is genuine or that an implementation is correct.
Nothing here runs commands from a record, reads other files, uses the network
or writes anything.

Kinds
    task-plan        dependency-aware plan for a substantial task (optional)
    requirements     requirement list with traceability to criteria and evidence
    handoff          compact hand-off between two capabilities
    strategy-change  record of changing approach after new evidence
    state-model      states and transitions of an interactive feature
"""

from __future__ import annotations

import json
import re
from collections import deque

_A = None  # the artifacts module; bound by artifacts.py after it defines its helpers

CAPABILITIES = ("core", "verify", "design", "engineering", "flux", "research", "memory", "product", "workflow")
ID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_.-]{0,39}$")
MAX_TASKS = 40
MAX_STRING = 400


def bind(module) -> None:
    """Share artifacts.py's vocabulary: one identifier rule for criteria, requirements, tasks and decisions."""
    global _A, ID_RE
    _A = module
    ID_RE = module.ID_RE


def _t(v) -> str:
    return v.strip() if isinstance(v, str) else ""


def _slist(v) -> bool:
    return isinstance(v, list) and all(isinstance(x, str) and x.strip() for x in v)


def _fields(obj, required, allowed, where):
    return _A._fields(obj, required, allowed, where)


def _object(doc, kind):
    return _A._object(doc, kind)


def _too_long(doc, path="$") -> list[str]:
    errs = []
    for p, _k, v in _A._walk(doc):
        if isinstance(v, str) and len(v) > MAX_STRING:
            errs.append(f"{p}: text is {len(v)} characters; keep records compact (max {MAX_STRING}) and reference files instead")
    return errs


# ------------------------------------------------------------------ task plan
TASK_FIELDS = {"id", "objective", "depends_on", "inputs", "outputs", "acceptance", "status", "evidence", "blockers",
               "requirements"}
PLAN_FIELDS = {"kind", "objective", "tasks", "notes"}
TASK_STATUSES = ("pending", "in_progress", "blocked", "done", "dropped")


def _cycle(graph: dict[str, list[str]]) -> list[str] | None:
    WHITE, GREY, BLACK = 0, 1, 2
    colour = {n: WHITE for n in graph}
    stack: list[str] = []

    def visit(n: str):
        colour[n] = GREY
        stack.append(n)
        for m in graph[n]:
            if m not in graph:
                continue
            if colour[m] == GREY:
                return stack[stack.index(m):] + [m]
            if colour[m] == WHITE:
                found = visit(m)
                if found:
                    return found
        stack.pop()
        colour[n] = BLACK
        return None

    for n in graph:
        if colour[n] == WHITE:
            found = visit(n)
            if found:
                return found
    return None


def _plan_tasks(doc) -> tuple[list[str], dict[str, dict]]:
    errs, by_id = [], {}
    tasks = doc.get("tasks")
    if not isinstance(tasks, list) or not tasks:
        return ["tasks must be a non-empty list"], {}
    if len(tasks) > MAX_TASKS:
        errs.append(f"plan has {len(tasks)} tasks (max {MAX_TASKS}); group work into fewer units or plan in phases")
    for i, t in enumerate(tasks):
        where = f"tasks[{i}]"
        if not isinstance(t, dict):
            errs.append(f"{where}: must be an object")
            continue
        errs += _fields(t, {"id", "objective", "status"}, TASK_FIELDS, where)
        tid = t.get("id")
        if not (isinstance(tid, str) and ID_RE.match(tid)):
            errs.append(f"{where}: id must match {ID_RE.pattern}")
        if "requirements" in t and not (_slist(t["requirements"]) and all(ID_RE.match(x) for x in t["requirements"])):
            errs.append(f"{where}: requirements must be a list of requirement ids")
            continue
        if tid in by_id:
            errs.append(f"{where}: duplicate task id '{tid}'")
            continue
        by_id[tid] = t
        if not _t(t.get("objective")):
            errs.append(f"{tid}: objective must be non-empty text")
        if t.get("status") not in TASK_STATUSES:
            errs.append(f"{tid}: status must be one of {TASK_STATUSES}")
        for f in ("depends_on", "inputs", "outputs", "acceptance", "evidence", "blockers"):
            if f in t and not _slist(t[f]):
                errs.append(f"{tid}: {f} must be a list of non-empty strings")
    return errs, by_id


def validate_task_plan(doc) -> list[str]:
    errs = _object(doc, "task-plan")
    if errs:
        return errs
    errs = _A.privacy_errors(doc) + _too_long(doc)
    errs += _fields(doc, {"objective", "tasks"}, PLAN_FIELDS, "task-plan")
    if not _t(doc.get("objective")):
        errs.append("objective must be non-empty text")
    terrs, by_id = _plan_tasks(doc)
    errs += terrs
    graph = {tid: [d for d in t.get("depends_on", []) if isinstance(d, str)] for tid, t in by_id.items()}
    for tid, deps in graph.items():
        for d in deps:
            if d == tid:
                errs.append(f"{tid}: depends on itself")
            elif d not in by_id:
                errs.append(f"{tid}: depends on unknown task '{d}'")
    cyc = _cycle({k: [d for d in v if d != k] for k, v in graph.items()})
    if cyc:
        errs.append("dependency cycle: " + " -> ".join(cyc))
    for tid, t in by_id.items():
        status, deps = t.get("status"), [d for d in graph[tid] if d in by_id]
        if status != "dropped" and not t.get("acceptance"):
            errs.append(f"{tid}: needs at least one observable acceptance criterion")
        if status == "done":
            if not t.get("evidence"):
                errs.append(f"{tid}: marked done without evidence references")
            for d in deps:
                ds = by_id[d].get("status")
                if ds == "dropped":
                    errs.append(f"{tid}: marked done but depends on dropped task '{d}'; remove the dependency or restore '{d}'")
                elif ds != "done":
                    errs.append(f"{tid}: marked done but prerequisite '{d}' is {ds}")
            if t.get("blockers"):
                errs.append(f"{tid}: marked done but still lists blockers")
        if status == "in_progress":
            for d in deps:
                if by_id[d].get("status") not in ("done",):
                    errs.append(f"{tid}: in progress before prerequisite '{d}' is done ({by_id[d].get('status')})")
            if t.get("blockers"):
                errs.append(f"{tid}: in progress but lists blockers; set it to blocked or clear them")
        if status == "blocked" and not t.get("blockers"):
            errs.append(f"{tid}: blocked without naming the blocker")
        if status == "pending" and t.get("evidence"):
            errs.append(f"{tid}: pending but carries evidence; if work happened the status is wrong")
    # tasks that can never become ready because a transitive prerequisite was dropped
    def dead(tid: str, seen: set[str]) -> str | None:
        for d in graph.get(tid, []):
            if d in by_id and d not in seen:
                if by_id[d].get("status") == "dropped":
                    return d
                found = dead(d, seen | {d})
                if found:
                    return found
        return None
    if not cyc:
        for tid, t in by_id.items():
            if t.get("status") in ("pending", "blocked", "in_progress"):
                d = dead(tid, {tid})
                if d:
                    errs.append(f"{tid}: unreachable, because prerequisite '{d}' was dropped")
    return errs


def analyze_plan(doc: dict) -> dict:
    """Order, ready work, independent groups. Assumes a structurally valid, acyclic plan."""
    tasks = {t["id"]: t for t in doc["tasks"]}
    deps = {tid: [d for d in t.get("depends_on", []) if d in tasks] for tid, t in tasks.items()}
    level: dict[str, int] = {}

    def depth(n: str) -> int:
        if n not in level:
            level[n] = 0 if not deps[n] else 1 + max(depth(d) for d in deps[n])
        return level[n]

    for n in tasks:
        depth(n)
    order = sorted(tasks, key=lambda n: (level[n], list(tasks).index(n)))
    groups: dict[int, list[str]] = {}
    for n in order:
        groups.setdefault(level[n], []).append(n)
    open_tasks = [n for n in order if tasks[n].get("status") in ("pending", "blocked", "in_progress")]
    ready = [n for n in open_tasks if tasks[n].get("status") == "pending"
             and all(tasks[d].get("status") == "done" for d in deps[n])]
    return {
        "order": order,
        "levels": [groups[k] for k in sorted(groups)],
        "ready_now": ready,
        "blocked": {n: tasks[n].get("blockers", []) for n in open_tasks if tasks[n].get("status") == "blocked"},
        "critical_path_length": (max(level.values()) + 1) if level else 0,
        "note": ("Tasks in the same level do not depend on each other and could be done in any order. That is not "
                 "authorization to run them concurrently or to start other agents."),
    }


# ------------------------------------------------------------------ requirements and traceability
REQ_FIELDS = {"id", "text", "priority", "source", "status", "criteria", "implemented_in", "evidence",
              "removed_reason", "approved_by"}
REQ_DOC_FIELDS = {"kind", "requirements", "notes"}
PRIORITIES = ("MUST", "SHOULD", "MAY", "MUST_NOT", "UNKNOWN")
SOURCES = ("user", "project", "host", "inferred", "assumed")
REQ_STATUSES = ("open", "implemented", "verified", "removed", "deferred")
TRUSTED_SOURCES = ("user", "project", "host")


def validate_requirements(doc, acceptance=None) -> list[str]:
    errs = _object(doc, "requirements")
    if errs:
        return errs
    errs = _A.privacy_errors(doc) + _too_long(doc)
    errs += _fields(doc, {"requirements"}, REQ_DOC_FIELDS, "requirements")
    reqs = doc.get("requirements")
    if not isinstance(reqs, list) or not reqs:
        return errs + ["requirements must be a non-empty list"]
    seen: dict[str, dict] = {}
    for i, r in enumerate(reqs):
        where = f"requirements[{i}]"
        if not isinstance(r, dict):
            errs.append(f"{where}: must be an object")
            continue
        errs += _fields(r, {"id", "text", "priority", "source", "status"}, REQ_FIELDS, where)
        rid = r.get("id")
        if not (isinstance(rid, str) and ID_RE.match(rid)):
            errs.append(f"{where}: id must match {ID_RE.pattern}")
            continue
        if rid in seen:
            errs.append(f"{where}: duplicate requirement id '{rid}'")
            continue
        seen[rid] = r
        if not _t(r.get("text")):
            errs.append(f"{rid}: text must be non-empty (keep the user's meaning)")
        if r.get("priority") not in PRIORITIES:
            errs.append(f"{rid}: priority must be one of {PRIORITIES}")
        if r.get("source") not in SOURCES:
            errs.append(f"{rid}: source must be one of {SOURCES}")
        if r.get("status") not in REQ_STATUSES:
            errs.append(f"{rid}: status must be one of {REQ_STATUSES}")
        for f in ("criteria", "implemented_in", "evidence"):
            if f in r and not _slist(r[f]):
                errs.append(f"{rid}: {f} must be a list of non-empty strings")

    criteria_ids: set[str] | None = None
    results: dict[str, str] = {}
    if isinstance(acceptance, dict):
        cerrs, crit = _A.check_criteria(acceptance.get("criteria"))
        if cerrs:
            errs.append("acceptance file has invalid criteria: " + "; ".join(cerrs[:3]))
        criteria_ids = set(crit)
        if "evidence" in acceptance:
            try:
                results = _A.summarize(acceptance)
            except (AttributeError, TypeError, KeyError):
                results = {}
    linked: set[str] = set()
    for rid, r in seen.items():
        pr, st, src = r.get("priority"), r.get("status"), r.get("source")
        crits = r.get("criteria") or []
        if pr in ("MUST", "MUST_NOT") and src not in TRUSTED_SOURCES:
            errs.append(f"{rid}: {pr} requirement has source '{src}'; only requirements stated by the user, found in the "
                        "project or imposed by the host can be MUST. Mark it SHOULD or UNKNOWN until confirmed")
        if pr == "UNKNOWN" and st in ("implemented", "verified"):
            errs.append(f"{rid}: UNKNOWN requirement marked {st}; resolve the question first")
        if pr in ("MUST", "SHOULD", "MUST_NOT") and st not in ("removed", "deferred") and not crits:
            errs.append(f"{rid}: {pr} requirement has no acceptance criterion")
        if st in ("implemented", "verified") and pr != "MUST_NOT" and not r.get("implemented_in"):
            errs.append(f"{rid}: marked {st} without implemented_in")
        if pr == "MUST_NOT" and r.get("implemented_in"):
            errs.append(f"{rid}: a prohibition cannot have an implementation location; use criteria that check it is respected")
        if st == "verified" and not r.get("evidence"):
            errs.append(f"{rid}: marked verified without evidence references")
        if st == "removed":
            if not _t(r.get("removed_reason")):
                errs.append(f"{rid}: removed without removed_reason")
            if pr in ("MUST", "MUST_NOT") and not _t(r.get("approved_by")):
                errs.append(f"{rid}: a {pr} requirement was removed without approved_by; do not drop requirements silently")
        if st == "deferred" and not _t(r.get("removed_reason")):
            errs.append(f"{rid}: deferred without a reason")
        for c in crits:
            linked.add(c)
            if criteria_ids is not None and c not in criteria_ids:
                errs.append(f"{rid}: criterion '{c}' does not exist in the acceptance file")
        if results and st == "verified":
            for c in crits:
                if c in results and results[c] != "passed":
                    errs.append(f"{rid}: marked verified but criterion '{c}' is {results[c]} in the evidence file")
    if criteria_ids is not None:
        orphans = sorted(criteria_ids - linked)
        if orphans:
            errs.append(f"acceptance criteria not linked to any requirement: {orphans}")
    return errs


def trace_summary(doc: dict) -> dict:
    counts: dict[str, int] = {}
    open_must = []
    for r in doc.get("requirements", []):
        counts[r.get("status", "?")] = counts.get(r.get("status", "?"), 0) + 1
        if r.get("priority") in ("MUST", "MUST_NOT") and r.get("status") not in ("verified", "removed", "deferred"):
            open_must.append(r.get("id"))
    return {"by_status": counts, "must_not_yet_verified": open_must,
            "note": "Structural traceability only; it does not show the implementation meets a requirement."}


# ------------------------------------------------------------------ handoff
HANDOFF_FIELDS = {"kind", "deliverable", "from", "to", "requirements", "decisions", "state", "inputs",
                  "expected_output", "constraints", "evidence", "open_questions", "next_action", "status", "delta"}
HANDOFF_STATUSES = ("in_progress", "blocked", "complete")
DELTA_FIELDS = {"base", "changed", "still_valid", "stale_evidence", "added_requirements", "changed_requirements"}
DECISION_FIELDS = {"id", "topic", "text", "owner", "status", "superseded_by", "reason"}
# Single source of truth: which capability owns which shared fact.
OWNERSHIP = {
    "brief": "product", "journeys": "product", "priorities": "product",
    "direction": "design", "visual-system": "design",
    "architecture": "engineering", "implementation": "engineering",
    "sources": "research", "versions": "research",
    "acceptance": "verify", "evidence": "verify", "completion": "verify",
    "context-policy": "flux", "resource-policy": "flux",
    "continuity": "memory",
    "routing": "core", "profile": "core",
    "workflow-contract": "workflow", "deliverable-format": "workflow",
}
DECISION_STATUSES = ("established", "provisional", "superseded")
MAX_HANDOFF_CHARS = 4000


def _chars(doc) -> int:
    return len(json.dumps(doc, ensure_ascii=False))


def _delta_errors(delta) -> list[str]:
    """A delta handoff points at a stable earlier artifact and lists only what changed."""
    if not isinstance(delta, dict):
        return ["delta must be an object"]
    errs = _fields(delta, {"base"}, DELTA_FIELDS, "delta")
    if "base" in delta and not (_t(delta["base"]) and len(delta["base"]) <= 200):
        errs.append("delta.base must name the earlier artifact (id, path or commit) in at most 200 characters")
    for f in DELTA_FIELDS - {"base"}:
        if f in delta and not _slist(delta[f]):
            errs.append(f"delta.{f} must be a list of non-empty strings")
    if not any(delta.get(f) for f in DELTA_FIELDS - {"base"}):
        errs.append("a delta must say what changed, what stays valid or what became stale")
    return errs


def validate_handoff(doc) -> list[str]:
    errs = _object(doc, "handoff")
    if errs:
        return errs
    errs = _A.privacy_errors(doc) + _too_long(doc)
    errs += _fields(doc, {"deliverable", "from", "to", "expected_output", "next_action"}, HANDOFF_FIELDS, "handoff")
    for f in ("deliverable", "expected_output", "next_action"):
        if f in doc and not _t(doc[f]):
            errs.append(f"{f} must be non-empty text")
    for f in ("from", "to"):
        if f in doc and doc[f] not in CAPABILITIES:
            errs.append(f"{f} must be one of {CAPABILITIES}")
    if doc.get("from") and doc.get("from") == doc.get("to"):
        errs.append("from and to are the same capability; a handoff moves work between capabilities")
    for f in ("requirements", "inputs", "constraints", "evidence"):
        if f in doc and not _slist(doc[f]):
            errs.append(f"{f} must be a list of non-empty strings")
    if "state" in doc and not _t(doc["state"]):
        errs.append("state must be non-empty text")
    if "status" in doc and doc["status"] not in HANDOFF_STATUSES:
        errs.append(f"status must be one of {HANDOFF_STATUSES}")
    if "delta" in doc:
        errs += _delta_errors(doc["delta"])
    ids: dict[str, dict] = {}
    decisions = doc.get("decisions", [])
    if not isinstance(decisions, list):
        errs.append("decisions must be a list")
        decisions = []
    for i, d in enumerate(decisions):
        where = f"decisions[{i}]"
        if not isinstance(d, dict):
            errs.append(f"{where}: must be an object")
            continue
        errs += _fields(d, {"id", "topic", "text", "owner", "status"}, DECISION_FIELDS, where)
        did = d.get("id")
        if did in ids:
            errs.append(f"{where}: duplicate decision id '{did}'")
        elif isinstance(did, str):
            ids[did] = d
        if d.get("status") not in DECISION_STATUSES:
            errs.append(f"{where}: status must be one of {DECISION_STATUSES}")
        topic = d.get("topic")
        if topic not in OWNERSHIP:
            errs.append(f"{where}: topic must be one of {sorted(OWNERSHIP)}")
        elif d.get("owner") != OWNERSHIP[topic]:
            errs.append(f"{where}: '{topic}' is owned by {OWNERSHIP[topic]}, not {d.get('owner')}; "
                        "keep one source of truth for each shared fact")
    for d in decisions:
        if isinstance(d, dict) and d.get("status") == "superseded":
            sb = d.get("superseded_by")
            if sb not in ids or ids[sb] is d:
                errs.append(f"decision '{d.get('id')}': superseded without a valid superseded_by decision")
            elif ids[sb].get("topic") != d.get("topic"):
                errs.append(f"decision '{d.get('id')}': superseded by a decision about a different topic")
            if not _t(d.get("reason")):
                errs.append(f"decision '{d.get('id')}': superseding an established fact needs a reason (new evidence)")
    oq = doc.get("open_questions", [])
    if not isinstance(oq, list):
        errs.append("open_questions must be a list")
    else:
        for i, q in enumerate(oq):
            if not (isinstance(q, dict) and _t(q.get("question")) and isinstance(q.get("blocking"), bool)):
                errs.append(f"open_questions[{i}]: needs 'question' and boolean 'blocking'")
    if _chars(doc) > MAX_HANDOFF_CHARS:
        errs.append(f"handoff is {_chars(doc)} characters (max {MAX_HANDOFF_CHARS}); it is a summary, not a transcript or a copy of instructions")
    return errs


# ------------------------------------------------------------------ strategy change (adapt)
CHANGE_FIELDS = {"kind", "trigger", "failure_class", "previous_approach", "attempts", "new_evidence", "new_approach",
                 "what_changed", "preserved_work", "assumption_updated", "profile_change", "retry_justification",
                 "adds_dependency", "dependency_justification", "destructive", "approved_by", "verification",
                 "unresolved_blockers"}
TRIGGERS = ("api_unavailable", "technology_mismatch", "dependency_incompatible", "test_failed", "tool_unavailable",
            "asset_missing", "assumption_contradicted", "complexity_underestimated", "regression_introduced",
            "resource_limit")
FAILURE_CLASSES = ("transient", "unsupported_capability", "invalid_assumption", "incorrect_implementation",
                   "external_dependency", "permission_limitation", "missing_requirement", "environment_inconsistency")
PROFILES = ("eco", "balanced", "apex")
CIRCUMVENT = re.compile(r"\b(bypass|circumvent|work ?around the (permission|sandbox|limit)|disable (the )?(sandbox|approval|"
                        r"permission)|sudo|chmod 777|--no-verify|--force)\b", re.I)


def _norm(text: str) -> str:
    return re.sub(r"\W+", " ", text.lower()).strip()


def validate_strategy_change(doc) -> list[str]:
    errs = _object(doc, "strategy-change")
    if errs:
        return errs
    errs = _A.privacy_errors(doc) + _too_long(doc)
    errs += _fields(doc, {"trigger", "failure_class", "previous_approach", "attempts", "new_approach", "verification"},
                    CHANGE_FIELDS, "strategy-change")
    trig = doc.get("trigger")
    if not (isinstance(trig, dict) and trig.get("class") in TRIGGERS and _t(trig.get("observed"))
            and _t(trig.get("evidence_ref"))):
        errs.append(f"trigger needs 'class' {TRIGGERS}, the 'observed' failure and an 'evidence_ref'")
    fc = doc.get("failure_class")
    if fc not in FAILURE_CLASSES:
        errs.append(f"failure_class must be one of {FAILURE_CLASSES}")
    for f in ("previous_approach", "new_approach", "verification"):
        if f in doc and not _t(doc[f]):
            errs.append(f"{f} must be non-empty text")
    att = doc.get("attempts")
    if not (isinstance(att, int) and not isinstance(att, bool) and att >= 1):
        errs.append("attempts must be an integer >= 1 (how many times the previous approach was tried)")
    same = _norm(_t(doc.get("previous_approach"))) == _norm(_t(doc.get("new_approach"))) and _t(doc.get("new_approach"))
    if fc == "transient":
        if same and not _t(doc.get("retry_justification")):
            errs.append("retrying the same approach needs retry_justification (why the failure is expected not to recur)")
        if same and isinstance(att, int) and att >= 2:
            errs.append("a transient failure repeated twice is no longer treated as transient; change the approach")
    elif fc in FAILURE_CLASSES:
        if same:
            errs.append(f"{fc}: the new approach is identical to the previous one; retrying will not change the evidence")
        if not _t(doc.get("what_changed")):
            errs.append("what_changed must say how the new approach differs materially from the previous one")
    if fc == "invalid_assumption" and not _t(doc.get("assumption_updated")):
        errs.append("invalid_assumption: state the corrected assumption in assumption_updated")
    if fc == "missing_requirement" and doc.get("new_evidence") is not True:
        errs.append("missing_requirement: record new_evidence true only after the requirement was obtained or confirmed")
    if fc in ("permission_limitation", "unsupported_capability") and CIRCUMVENT.search(_t(doc.get("new_approach"))):
        errs.append(f"{fc}: the new approach appears to work around a limit; choose a supported alternative or report the blocker")
    if fc == "external_dependency" and not (_t(doc.get("what_changed")) or _slist(doc.get("unresolved_blockers"))):
        errs.append("external_dependency: name what changed or list unresolved_blockers")
    if doc.get("adds_dependency") is True and not _t(doc.get("dependency_justification")):
        errs.append("adds_dependency needs dependency_justification (why the task needs it; not a generic recovery step)")
    if doc.get("destructive") is True and not _t(doc.get("approved_by")):
        errs.append("a destructive step needs approved_by (the user or host permission)")
    if "preserved_work" in doc and not _slist(doc["preserved_work"]):
        errs.append("preserved_work must be a list of strings")
    if "unresolved_blockers" in doc and not _slist(doc["unresolved_blockers"]):
        errs.append("unresolved_blockers must be a list of strings")
    pc = doc.get("profile_change")
    if pc is not None:
        if not (isinstance(pc, dict) and pc.get("from") in PROFILES and pc.get("to") in PROFILES and _t(pc.get("reason"))):
            errs.append(f"profile_change needs 'from' and 'to' in {PROFILES} and a 'reason'")
        elif pc["from"] == pc["to"]:
            errs.append("profile_change: from and to are the same")
    return errs


# ------------------------------------------------------------------ state model
STATE_KINDS = ("initial", "loading", "empty", "ready", "editing", "saving", "success", "error_recoverable",
               "error_blocking", "offline", "terminal", "other")
STATE_FIELDS = {"kind", "feature", "initial", "states", "transitions"}
ERROR_KINDS = ("error_recoverable", "error_blocking")
OK_KINDS = ("ready", "empty", "success", "editing", "initial", "other", "offline")


def validate_state_model(doc) -> list[str]:
    errs = _object(doc, "state-model")
    if errs:
        return errs
    errs = _A.privacy_errors(doc) + _too_long(doc)
    errs += _fields(doc, {"feature", "initial", "states", "transitions"}, STATE_FIELDS, "state-model")
    if "feature" in doc and not _t(doc["feature"]):
        errs.append("feature must be non-empty text")
    states: dict[str, dict] = {}
    for i, s in enumerate(doc.get("states") if isinstance(doc.get("states"), list) else []):
        where = f"states[{i}]"
        if not (isinstance(s, dict) and isinstance(s.get("id"), str) and s["id"].strip()):
            errs.append(f"{where}: needs an 'id'")
            continue
        if s["id"] in states:
            errs.append(f"{where}: duplicate state '{s['id']}'")
            continue
        if s.get("kind") not in STATE_KINDS:
            errs.append(f"{s['id']}: kind must be one of {STATE_KINDS}")
        states[s["id"]] = s
    if not isinstance(doc.get("states"), list) or not states:
        return errs + ["states must be a non-empty list"]
    if doc.get("initial") not in states:
        errs.append(f"initial '{doc.get('initial')}' is not a defined state")
    trans = doc.get("transitions")
    if not isinstance(trans, list):
        return errs + ["transitions must be a list"]
    out: dict[str, list[dict]] = {k: [] for k in states}
    seen_events: dict[tuple[str, str], str] = {}
    for i, t in enumerate(trans):
        where = f"transitions[{i}]"
        if not (isinstance(t, dict) and _t(t.get("from")) and _t(t.get("event")) and _t(t.get("to"))):
            errs.append(f"{where}: needs 'from', 'event' and 'to'")
            continue
        bad = [x for x in (t["from"], t["to"]) if x not in states]
        if bad:
            errs.append(f"{where}: undefined state {bad}")
            continue
        key = (t["from"], t["event"])
        if key in seen_events and seen_events[key] != t["to"] and not _t(t.get("guard")):
            errs.append(f"{where}: event '{t['event']}' in '{t['from']}' leads to both '{seen_events[key]}' and '{t['to']}' "
                        "without a guard; the outcome is ambiguous")
        seen_events.setdefault(key, t["to"])
        out[t["from"]].append(t)
    if doc.get("initial") in states:
        reach, queue = {doc["initial"]}, deque([doc["initial"]])
        while queue:
            for t in out[queue.popleft()]:
                if t["to"] not in reach:
                    reach.add(t["to"])
                    queue.append(t["to"])
        unreachable = sorted(set(states) - reach)
        if unreachable:
            errs.append(f"unreachable states: {unreachable}")
    for sid, s in states.items():
        kind, outs = s.get("kind"), out[sid]
        targets = {states[t["to"]].get("kind") for t in outs}
        if kind == "terminal" and outs:
            errs.append(f"{sid}: terminal state has outgoing transitions")
        if kind not in ("terminal", "error_blocking") and not outs:
            errs.append(f"{sid}: dead end; add a transition out or make it terminal")
        if kind == "error_recoverable" and not (targets - set(ERROR_KINDS)):
            errs.append(f"{sid}: recoverable error has no way back to a non-error state (retry, edit or dismiss)")
        if kind in ("saving", "loading"):
            if not targets & {"success", "ready", "empty"}:
                errs.append(f"{sid}: {kind} has no transition to a success or ready outcome")
            if not targets & set(ERROR_KINDS):
                errs.append(f"{sid}: {kind} has no transition to an error state; the failure path is missing")
        if kind == "error_blocking" and outs:
            errs.append(f"{sid}: blocking error has outgoing transitions; use error_recoverable if the user can recover")
    return errs


def state_summary(doc: dict) -> dict:
    kinds = {}
    for s in doc.get("states", []):
        kinds[s.get("kind")] = kinds.get(s.get("kind"), 0) + 1
    return {"states": len(doc.get("states", [])), "transitions": len(doc.get("transitions", [])), "by_kind": kinds,
            "note": "Structural check of a model. It does not show the implemented feature behaves this way; "
                    "tests of the real behaviour are still needed."}


EXTRA_VALIDATORS = {
    "task-plan": validate_task_plan,
    "requirements": validate_requirements,
    "handoff": validate_handoff,
    "strategy-change": validate_strategy_change,
    "state-model": validate_state_model,
}
