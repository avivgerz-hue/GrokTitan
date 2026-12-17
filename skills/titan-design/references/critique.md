# Visual critique and refinement

Read this to review an interface, your own or someone else's, and to decide what
to change next. Criticism must be specific, evidenced and tied to the brief.

## 1. Gather evidence first

| Evidence | How | Label in issues |
|---|---|---|
| Rendered screenshot | the host's browser or screenshot tool at the chosen viewports | `rendered` |
| Measurement | `scripts/layout_probe.mjs`, browser devtools values, `scripts/contrast.py` | `measured` |
| Source reading | HTML, CSS and components | `source` |
| User-supplied artifact | an image or link the user shared | `artifact` |

If you can't render, say so at the top of the critique: "Visual evaluation
limited to source-level analysis; no screenshots were taken." Never describe
how something looks if you haven't seen it rendered or been shown it.
`layout_probe.mjs` loads only local files and localhost pages. Don't point it at
remote or private sites. A control that exists and has a handler can still do nothing: to check one,
write the expected result in a spec and run `scripts/interaction_probe.mjs PAGE SPEC.json`; it checks only what
the spec states.

## 2. Inspect in this order

Earlier problems make later ones moot.

1. **Function:** does the primary journey work? Are any controls dead, links
   broken, images broken, or console errors present?
2. **Accessibility:** names, focus, contrast and keyboard on the main path.
3. **Responsive:** overflow, clipping, overlaps and reachability at each chosen
   viewport.
4. **Hierarchy:** is the first thing seen the most important thing? Is there one
   primary action?
5. **Coherence with the brief:** do type, color, composition, imagery and motion
   express the visual thesis? Is anything off-direction?
6. **Typography and spacing:** scale steps, measure, rhythm, alignment edges.
7. **Consistency:** like components look and behave alike; tokens are used.
8. **Content:** specific, honest copy; no fabricated proof; placeholders labelled.
9. **Polish:** micro-alignment, optical balance, transitions.

## 3. Write issues, not impressions

Each issue has these fields (JSON for `python3 scripts/design.py issues FILE`):

```json
{"id": "I1", "location": "Header nav at 390px", "observation": "Account button extends 38px past the right edge",
 "evidence": "rendered 390x844 screenshot; layout_probe: overflowRight=38 for button.account", "evidence_type": "measured",
 "impact": "Users cannot reach account settings on small phones", "severity": "blocking",
 "correction": "Move account into the menu sheet below 480px", "verification": "Re-run layout_probe at 390px; expect no overflow"}
```

- "Make it more premium", "improve the layout" or "add personality" aren't issues.
  Name the element, what is wrong, and why it matters to this user.
- **Subjective** observations cite the brief: "The rounded pill buttons contradict
  the thesis of 'sharp, specimen-label precision'; use 2px radius."
- Keep facts and taste separate: `evidence_type` tells the reader which one it is.

## 4. Severity

| Severity | Meaning | Examples |
|---|---|---|
| `blocking` | broken function, inaccessible primary action, major layout failure, unmet explicit requirement | page overflow on mobile, unlabeled checkout button, dead primary CTA |
| `high` | clear hierarchy problem, significant responsive or usability friction, inconsistency users notice | primary action below secondary content, inconsistent button styles, unreadable muted text |
| `polish` | minor spacing, alignment, motion or typography refinement | uneven card padding, slightly heavy shadow |
| `preference` | an alternative without demonstrated benefit | a different accent hue that also passes contrast |

Blocking issues need `rendered`, `measured`, `source` or `artifact` evidence, not
judgment alone. Preferences are
never blocking.

## 5. Refinement loop

1. Implement the whole first version before polishing parts of it.
2. Render, inspect (section 2) and list issues.
3. Fix **blocking** issues. This is failure recovery under Titan Core rules,
   needed in every profile.
4. Spend the profile's refinement passes on **high** issues, then polish:

   | Profile | Passes | Scope |
   |---|---|---|
   | ECO | 0 | fix the requested thing and blocking issues; verify the affected viewport |
   | BALANCED | 1 | high-impact issues from one rendered review |
   | APEX | up to 2 planned | high-impact issues, then the most visible polish; a third only for a concrete blocking or high issue found by a check |

5. In each pass, change only what the issues name. Re-render the same viewports
   and confirm each fix.
6. Stop when acceptance criteria pass and no blocking or high issues remain, or
   when the budget is spent. Leftover polish and preferences go in the report as
   follow-ups.

Don't rewrite working screens, switch the visual direction mid-refinement
without evidence, or chase preferences. No design is perfect, so don't claim it
is.

## 6. Report

Include: viewports inspected and the tools used; issues fixed (id, severity);
issues remaining; checks run and their results; what was not verified (for
example, "no screen reader testing", "no screenshots: source-level only").
