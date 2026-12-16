# Finding and weighing sources

Read this for research that goes beyond a single documentation lookup:
comparisons, conflicting sources, or a synthesis the user will rely on.

## Search tactics

- Start from the vendor's documentation site or repository, not a general web
  search, when you know the vendor.
- Search with the exact identifiers: the method name, error message, config key
  or version number. Quote exact error strings.
- Check the version that a page describes: version selectors, URL paths, or the
  "last updated" date. Unversioned pages may describe only the latest release.
- For behaviour in a specific release, read the changelog or migration guide
  between the installed version and the one the docs describe.
- For a package's actual API, the installed source and type definitions in the
  project beat any web page.
- Stop when the claim the decision needs is supported by a primary source. One
  good source beats five weak ones.

## Comparing options

Compare only the options that could really fit the constraints. Use the
criteria that matter for this decision:
- fit with the existing stack;
- required features, as verified in the docs;
- maintenance activity (recent releases, open critical issues);
- licence;
- size and transitive dependencies;
- security history;
- migration cost;
- the team's familiarity, if the user mentions it.

Present a short table and a recommendation with the deciding reason. Don't
declare a winner on popularity alone.

## Conflicts

When sources disagree:

1. Check whether they describe different versions, platforms or configurations.
   That is the most common cause.
2. Prefer the primary source for the exact version, then release notes, then
   maintainer statements, then community reports.
3. If you can, reproduce the behaviour cheaply and safely in a test or the
   REPL. Observation beats documentation, but note the discrepancy.
4. If it stays unresolved, report both positions, which one you acted on, and
   how to settle it.

## Synthesis

- Lead with the answer or recommendation, not the search story.
- Tie each important claim to its source and the date you checked it.
- Keep verified facts, inferences and assumptions visibly separate.
- Give the confidence and the reason for it: "high: official docs for v4.2
  plus the installed type definitions agree".
- List open questions only if they affect the decision.

## Without network access

Work from the local sources: installed packages, lockfiles, vendored docs, man
pages and `--help` output of installed tools (read-only commands). Say
explicitly that external documentation wasn't consulted, and mark claims that
depend on it as unverified.
