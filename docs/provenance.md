# Provenance and verification

**Release files are unsigned.** The release manifest says so (`"signing": {"status": "unsigned"}`), and `release.py verify` rejects any other status until signatures exist and have been verified.

## What you can verify today

1. **Source revision.** `release-manifest.json` records the git commit the files were built from and whether the working tree was clean. A build from uncommitted changes says `uncommitted-changes`; do not treat it as a release.
2. **Reproducible build.** The same source gives byte-identical zips: sorted entries, fixed timestamps, no build time, no absolute paths. Rebuild and compare:
   ```bash
   python3 tools/release.py build --out ./my-build
   python3 tools/release.py verify ./my-build
   ```
   then compare `./my-build/SHA256SUMS` with the one you were given. Equal checksums from your own build of a commit you trust show the files match that source.
3. **Integrity.** `release.py verify DIR` checks the manifest, checksums, sizes, file set, inner package version, and that each package carries LICENSE and THIRD_PARTY_NOTICES.md. It reads files only.

## What a checksum does not show

A checksum identifies content relative to an expected value. It does not show who produced the content, and it does not protect you if a publisher (or someone who altered a download page) controls both the file and the expected value. Get the expected value from somewhere you trust independently, or build from source yourself.

## Options for stronger provenance (not done)

| Option | Cost | Needs | Trust assumption | Status |
|---|---|---|---|---|
| Signed git commits or tags | free | A signing key held by the maintainer | You trust the maintainer's published key | Not done. The project never generated or searched for keys. A maintainer decision |
| Keyless artifact signing and build attestations through a hosted CI | not assessed: depends on the provider's current terms | A working remote CI run, an identity provider and a transparency log | You trust the CI provider and the workflow definition | **Blocked**: no remote CI run has started. Not assessed here: no current official documentation was consulted for it, so no claim is made about how it works or what it costs |
| Published checksums with a signed release note | free | A signing key | As above | Not done |
| Independent reproduction by contributors | free | Contributors running `release.py rehearse` and comparing | You trust several independent builders | Possible now |

No key was created and no signing tool was used. When any option is adopted, update this page, the release manifest schema, and the claim `signed-artifacts` in `docs/claims-registry.json` together, and only after a signature has been verified.

## Reporting

A mismatch between a published checksum and your own reproducible build is worth reporting: use the issue form for installation problems, or [SECURITY.md](../SECURITY.md) if you suspect tampering.
