# Improvement register

Improvement register for Milestone 08 planning. Types are kept apart on purpose: a local-defect has evidence from a local test or measurement; an architecture-opportunity is a limit or idea with no observed live weakness; a hypothesis-needs-live-validation cannot be settled without authorised live runs. Edit this JSON, then run `python3 tools/titan_eval.py register --write`.

## Local defect (4)

### IR-01 Mutation tests assert only that some error occurred (P1, partly-fixed)

- **Problem or need:** About 110 existing tests assert `assertTrue(validator(...))`, which passes for the wrong error as well as the right one.
- **Evidence:** An AST scan of tests/ found `assertTrue(<validator call>)` in 8 files; 12 in test_titan_verify.py were strengthened in M07. (`tests/test_titan_verify.py`)
- **Capability:** Verify, Core, Design tests
- **Proposal:** Strengthen each to assert the specific message fragment; the new scenario suites already do this for verify, research, product, memory and workflow.
- **Expected benefit:** A broken validator rule can no longer hide behind another error.
- **Complexity:** small
- **Context overhead:** none
- **Security:** none
- **Verification:** Mutate the validator rule and confirm the test fails.
- **Dependencies:** none
- **Remaining uncertainty:** Which of the remaining ~100 deserve rewriting is a judgement.

### IR-03 APEX routes exceed their advisory context targets (P1, open)

- **Problem or need:** apex-premium-website plans 17,582 and apex-complete-app 18,534 estimated tokens initially against advisory targets of 14,000. The targets are reported, never enforced.
- **Evidence:** tools/titan_eval.py context shows planned vs advisory target for each route. (`docs/local-evaluation-report.md`)
- **Capability:** Core, context planner
- **Proposal:** Either justify the targets as aspirational or reduce APEX initial loading by deferring more references; decide after live evidence on whether APEX quality needs them.
- **Expected benefit:** Smaller APEX footprint if quality does not suffer.
- **Complexity:** medium
- **Context overhead:** reduces
- **Security:** none
- **Verification:** Re-run `titan_eval.py context`; quality needs live comparison.
- **Dependencies:** M08 design of selective loading
- **Remaining uncertainty:** Whether the extra context improves results is unmeasured (hypothesis).

### IR-02 Tautological assertion in the engineering harness test (P2, fixed)

- **Problem or need:** `assertLess(len(failed), ran + 1)` is true whenever the count is sane, so it checked nothing.
- **Evidence:** Found by manual audit of tests/test_engineering_benchmarks.py. (`tests/test_engineering_benchmarks.py`)
- **Capability:** Evaluation harness
- **Proposal:** Replaced by consistency checks between parsed counts and the failing-test list.
- **Expected benefit:** The harness parsing check is now meaningful.
- **Complexity:** trivial
- **Context overhead:** none
- **Security:** none
- **Verification:** tests/test_engineering_benchmarks.py
- **Dependencies:** none
- **Remaining uncertainty:** none

### IR-04 Memory and Verify disagree on email addresses in records (P2, open)

- **Problem or need:** A record containing an email address is rejected by titan-verify but only warned about by titan-memory.
- **Evidence:** Scenario memory/email-address-is-a-warning-not-an-error vs artifacts.privacy_errors. (`benchmarks/suites/scenarios/memory-scenarios.json`)
- **Capability:** Memory, Verify
- **Proposal:** Decide one policy for personal data across validators (reject, or warn everywhere) and document it.
- **Expected benefit:** Consistent privacy behaviour across capabilities.
- **Complexity:** small
- **Context overhead:** none
- **Security:** reduces unintended storage of personal data
- **Verification:** Add one scenario per validator for the chosen policy.
- **Dependencies:** none
- **Remaining uncertainty:** Warning may be intended for memory because users may choose to store contact names.

## Architecture opportunity (7)

### IR-05 Evidence records have no code-version field (P1, open)

- **Problem or need:** A verification pass recorded before later changes cannot be detected as outdated (scenario: stale-results-from-an-earlier-code-version).
- **Evidence:** Known gap recorded in the scenario suite. (`benchmarks/suites/scenarios/verify-evidence.json`)
- **Capability:** Verify
- **Proposal:** Add an optional commit or fingerprint per evidence item and a staleness check, as Memory already does for verification entries.
- **Expected benefit:** Detects stale verification evidence.
- **Complexity:** medium
- **Context overhead:** small
- **Security:** none
- **Verification:** Add scenarios for matching and changed fingerprints.
- **Dependencies:** Titan Memory fingerprint code
- **Remaining uncertainty:** Whether agents will fill the field in is a live question.

### IR-06 Research validator cannot compare claims with each other (P2, open)

- **Problem or need:** Different versions of the same dependency, or one source cited with different dates, are not flagged across claims.
- **Evidence:** Two documented gaps in the research scenarios. (`benchmarks/suites/scenarios/research-scenarios.json`)
- **Capability:** Research
- **Proposal:** Add optional `subject` to claims and a cross-claim consistency check.
- **Expected benefit:** Surfaces contradictory findings automatically.
- **Complexity:** medium
- **Context overhead:** small
- **Security:** none
- **Verification:** Scenarios research/different-versions... and contradictory-source-metadata... would flip to rejected.
- **Dependencies:** none
- **Remaining uncertainty:** Requires a stable subject naming convention.

### IR-07 Product briefs: no cross-checking of capabilities, priorities and acceptance (P2, open)

- **Problem or need:** Conflicting requirements, scope growth and acceptance criteria for optional capabilities are not detected.
- **Evidence:** Three documented gaps in the product scenarios. (`benchmarks/suites/scenarios/product-scenarios.json`)
- **Capability:** Product
- **Proposal:** Add optional links from acceptance criteria to capabilities and flag criteria that target optional or out-of-scope capabilities.
- **Expected benefit:** Catches priority inconsistencies.
- **Complexity:** medium
- **Context overhead:** small
- **Security:** none
- **Verification:** Scenarios product-brief/priority-inconsistency... would flip.
- **Dependencies:** none
- **Remaining uncertainty:** Contradictory requirements need human reading; only links can be checked.

### IR-08 Memory cannot detect contradictory current facts (P2, open)

- **Problem or need:** Two current entries that contradict each other are not flagged.
- **Evidence:** Documented gap. (`benchmarks/suites/scenarios/memory-scenarios.json`)
- **Capability:** Memory
- **Proposal:** A weak heuristic (same section, similar subject words, different values) would only produce warnings.
- **Expected benefit:** Fewer silent contradictions in project memory.
- **Complexity:** medium
- **Context overhead:** none
- **Security:** none
- **Verification:** Scenario memory/conflicting-current-facts.
- **Dependencies:** none
- **Remaining uncertainty:** High false-positive risk; keep as warning or skip.

### IR-09 No real tokenizer comparison (P2, open)

- **Problem or need:** All context sizes are characters/4 estimates, which can differ materially from real tokenizers.
- **Evidence:** Estimate is labelled everywhere; no measured error exists. (`docs/resource-measurement.md`)
- **Capability:** Flux, evaluation
- **Proposal:** Optionally accept a user-supplied local tokenizer count file, clearly labelled, without bundling a tokenizer.
- **Expected benefit:** Better calibration of the estimate.
- **Complexity:** small
- **Context overhead:** none
- **Security:** none
- **Verification:** Compare estimate with supplied counts on the eight routes.
- **Dependencies:** A tokenizer the contributor already has locally
- **Remaining uncertainty:** Which tokenizer matches Grok is unknown.

### IR-12 Better repository intelligence for large projects (P2, open)

- **Problem or need:** Titan Engineering's inventory lists manifests and tests but offers no dependency or symbol map. Whether agents are held back by this is unknown.
- **Evidence:** Opportunity only; no observed weakness.
- **Capability:** Engineering
- **Proposal:** Evaluate a compact import graph for supported languages as an optional helper.
- **Expected benefit:** Faster, cheaper orientation in unfamiliar repositories (hypothesis).
- **Complexity:** medium
- **Context overhead:** small when used
- **Security:** reads files only
- **Verification:** Fixture repositories with known structure.
- **Dependencies:** none
- **Remaining uncertainty:** Not demonstrated to be a bottleneck; do not build before evidence.

### IR-13 Reduce duplicated procedure text across skills (P2, open)

- **Problem or need:** Completion honesty, evidence statuses and security notes recur in several skills.
- **Evidence:** context_audit.py reports 0 errors and 0 warnings.
- **Capability:** All skills
- **Proposal:** Run the context audit's duplicate detector across all references after each milestone and move duplicates to one reference.
- **Expected benefit:** Less instruction duplication.
- **Complexity:** small
- **Context overhead:** reduces
- **Security:** none
- **Verification:** context_audit.py duplicate check stays at zero.
- **Dependencies:** none
- **Remaining uncertainty:** Current audit reports 0 warnings; benefit may be small.

## Hypothesis needs live validation (3)

### IR-10 Live behaviour of selective loading is unobserved (P0, open)

- **Problem or need:** Deferred references only help if a live agent actually reads them when needed.
- **Evidence:** No live run exists.
- **Capability:** Core, all specialists
- **Proposal:** Run smoke tests S4-S6 and the first paired benchmarks with explicit approval.
- **Expected benefit:** Evidence that progressive disclosure works on Grok.
- **Complexity:** large (needs approved requests)
- **Context overhead:** none
- **Security:** none
- **Verification:** docs/runtime-validation.md S4-S6
- **Dependencies:** Authorised host access and a request budget
- **Remaining uncertainty:** Entirely unknown until run.

### IR-11 Execution-profile effect on quality is unknown (P1, open)

- **Problem or need:** ECO may under-serve tasks and APEX may over-spend; neither is measured.
- **Evidence:** No live data.
- **Capability:** Core
- **Proposal:** Paired runs of one benchmark under each profile.
- **Expected benefit:** Evidence for or against the profile defaults.
- **Complexity:** large
- **Context overhead:** none
- **Security:** none
- **Verification:** docs/benchmark-protocol.md ablation configurations
- **Dependencies:** Authorised runs
- **Remaining uncertainty:** No data.

### IR-14 Skill discoverability on hosts is untested (P1, open)

- **Problem or need:** Descriptions are written to trigger on the right tasks, but trigger accuracy on Grok is unmeasured.
- **Evidence:** No live data.
- **Capability:** All skills
- **Proposal:** Prepare 20 should/should-not-trigger queries and run them on an authorised host.
- **Expected benefit:** Tuned descriptions.
- **Complexity:** medium
- **Context overhead:** none
- **Security:** none
- **Verification:** docs/runtime-validation.md S3
- **Dependencies:** Authorised host
- **Remaining uncertainty:** No data.
