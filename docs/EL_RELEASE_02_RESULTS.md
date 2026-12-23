# EL-RELEASE-02 — Final release preparation for PADC Evidence Lab 0.1.2

**HARDENED REFERENCE PROTOTYPE — FREEZE CANDIDATE.** Local final-version
qualification passed. The prepared `0.1.2` remains unpublished, pending final
technical and owner review.

## Source binding and review scope

- `release/v0.1.2` started clean at merged `main` and `origin/main`,
  [`dd4191bcdcf70eb65df988e6d9574c4f887fa43c`](https://github.com/HenricTBoehm/PADC-Evidence-Lab/commit/dd4191bcdcf70eb65df988e6d9574c4f887fa43c)
  (PR #15). Its tree is exactly the qualified RC1 tree
  `d0b6004436cde0740fcb476a8fbc41e49570a549`; a tree comparison was empty.
- Before edits, `python -m compileall -q src tests`, `python -m pytest --collect-only -qq`,
  `python -m pytest -ra` and `python -m pip check` passed: **63 collected and
  63 passed** (6.33 s). The [inspected RC1 CI run](https://github.com/HenricTBoehm/PADC-Evidence-Lab/actions/runs/51341127732)
  passed on Python 3.10–3.13; those are not final-version executions.
- The final snapshot changes package/module version metadata, active documentation,
  citation and proposed Zenodo metadata, and adds version-specific notes and
  validation. Normalizing the single version line in `src/padc_evidence_lab/__init__.py`
  and `pyproject.toml` gives byte-for-byte matches to RC1. The rest of `src/`,
  all tests, constraints and workflow are unchanged. No publication date or DOI
  was added.
- The historical v0.1.1.1 files, including its archived citation and Zenodo
  metadata, remain unchanged. The v0.1.1.1 checksum list still verifies **22/22**
  against the original tag. The [RC1 qualification record](EL_RELEASE_01_RESULTS.md),
  RC1 notes and validation, and all 14 entries in its detached checksum list
  were preserved and verified. RC1's original active metadata remains in its exact
  source export and merged tree. This work builds new artifacts in a separate
  directory; no RC1 artifact was renamed, rebuilt or overwritten.
- The exact final review snapshot is identified by the Git **tree object ID** in
  `SOURCE_TREE.txt` and the manifest, not by a final commit ID. It contains the
  uncommitted final-version changes. An alternate Git index was used for export;
  no commit or tag was created.

## Local checks and actual outcomes

| Check | Result |
|---|---|
| Final source export | `python -m compileall -q src tests`, collection, and `python -m pytest -ra`: PASS, **63/63**. |
| Isolated build | `PIP_NO_INDEX=1 PIP_FIND_LINKS=<wheelhouse> python -m build --outdir <bundle>`: PASS, new `0.1.2` sdist and wheel (wheel built from sdist). |
| Fresh offline installation | New venv; `pip install -c constraints.txt -r RESOLVED_REQUIREMENTS.txt <wheel>[dev]`, `pip check`, and `python -I` import/version checks: PASS. Distribution and module version `0.1.2`; imports resolve to the fresh venv. |
| Wheel suite outside checkout | `python -I -m pytest -ra -o pythonpath= <unpacked-sdist>/tests` from a neutral temporary directory: PASS, **63/63**, with source-path injection disabled. |
| Live stdio MCP | Full `tools/list` descriptors match live RC1 and the detached RC1 receipt. Normal capability and matrix scenarios, technical errors on filesystem write failure, unavailable follow-up, and explicit reopening all passed. Temporary synthetic state only. |
| Independent verification | `sha256sum -c SHA256SUMS_v0.1.2.txt` from the final bundle; verify `SOURCE_FILES.SHA256SUMS` from a separately unpacked source export; compare the manifest and both inventories: PASS. |

Debian 13.7 x86-64; CPython 3.13.5; MCP/mcp-types 2.3.0; Pydantic 2.14.1,
pydantic-core 2.50.1; pytest 9.2.0; AnyIO 4.16.0; pluggy 1.7.0; build 1.6.1;
isolated Hatchling 1.33.0; editable backend dependency editables 0.6. The build front
end used pip 26.3.1; the fresh environments used Debian's pip 25.1.1 wheel for
provisioning. The existing offline RC1 wheelhouse was reused. No package index
or external model calls were used. The recorded commands, timings and resolved
versions are in `QUALIFICATION.log`. A new final-version CI matrix was not run.

## Local bundle and disposition

`artifacts/el-release-02/v0.1.2/` contains the exact source archive, new sdist and
wheel, `SOURCE_TREE.txt`, `SOURCE_FILES.SHA256SUMS`, `RELEASE_MANIFEST_v0.1.2.json`,
`SHA256SUMS_v0.1.2.txt`, build inputs, execution/log receipts and the review diff.
The source inventory covers every file in the exact export. The manifest covers
the bundle payloads but excludes itself and the detached checksum list; the
detached list covers the manifest and all payloads and excludes itself. Generated
receipts are outside the frozen source archive; this report is included in it.
The [final release notes](../releases/v0.1.2/RELEASE_NOTES.md) and
[validation report](../releases/v0.1.2/VALIDATION.md) do not replace older records.

Fail-closed persistence yields technical unavailability, not a negative scientific
judgment. Explicit reopening preserves exact historical bindings and committed
intermediate state; an exception does not imply rollback. Qualification applies to
serial access with a single writer. It establishes no compound atomicity, crash
durability, cryptographic integrity of live state, multi-writer safety, empirical
PADC/DEA validation, or semantic adjudication.

For review, confirm the frozen tree and artifact inventory and decide whether to
repeat the CI matrix against the final-version diff before authorizing publication.
No push, merge, tag, publication date, GitHub release, Zenodo upload, or PyPI
publication was performed.
