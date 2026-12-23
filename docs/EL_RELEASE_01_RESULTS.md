# EL-RELEASE-01 — Qualification of PADC Evidence Lab 0.1.2rc1

**Disposition: PASS for local candidate qualification; ready for technical and
owner review.** This is an unpublished candidate. Publication and release
authorization are pending review.

## Baseline and reviewed diff

The clean branch `release/v0.1.2-rc1` started at
`2115ea4e97bda8370e304ccc857895fa68decaa6`, matching local `main` and `origin/main`.
Git history and the [merged PR #14](https://github.com/HenricTBoehm/PADC-Evidence-Lab/pull/14)
record identify its second parent as `0662b3fed84bedec5965b16d4bc731b3338c8545`,
the R01 correction. Before edits, `compileall`, collection of 63 cases,
`pytest -ra` (**63 passed**, 6.33 s) and `pip check` passed.

The candidate changes the package and module version, active documentation and
publication metadata only. The runtime diff is limited to `__version__`; tests,
dependency constraints and the workflow are unchanged. Existing source-extraction
protocol version and historical references in unchanged tool descriptions are
retained so the five MCP descriptors do not change. Candidate citation and
proposed Zenodo metadata omit release/publication dates.

The [historical layout](../releases/v0.1.1.1/README.md) was documented before copying
the previous root citation and Zenodo metadata and updating their active versions.
The historical validation, release notes, manifest, and checksum files stay in
place with their original bytes. All **22/22** old entries verified against the
export of tag `v0.1.1.1`; several had already diverged in the development checkout
before this task. The unchanged historical checksum file is not a candidate
checksum list. The [candidate validation report](../releases/v0.1.2rc1/VALIDATION.md)
separates the 24 → 46 → 54 → 62 → 63 trail, inspected PR CI, the independent
R01 counterexample and the new local runs.

## Local qualification and receipts

| Check | Disposition |
|---|---|
| Exact source export | PASS — compile clean and **63/63** in a constrained editable environment pointing at the exported source. |
| Isolated package build | PASS — wheel built from sdist using an offline wheelhouse. |
| Fresh install | PASS — `pip check`, installed metadata and module version `0.1.2rc1`, and import paths in the fresh wheel venv verified. |
| Installed wheel, outside checkout | PASS — **63/63** using the sdist test files and disabled pytest source-path injection. |
| Local MCP | PASS — five live descriptors match a baseline server built from the merged revision. Normal source/assessment/matrix behavior and the failed-write technical error, latch and restart were tested over stdio. |
| Candidate checksum verification | PASS — independent verification of the full bundle checksum list and exact source-tree inventory. |
| Candidate GitHub-style Python 3.10–3.13 matrix | NOT RUN — inspected the corrected PR's 4/4 CI result separately; this candidate was executed on local Python 3.13.5. |

The runs used Debian 13.7, CPython 3.13.5, MCP/mcp-types 2.3.0,
Pydantic 2.14.1, pydantic-core 2.50.1, pytest 9.2.0, AnyIO 4.16.0, pluggy 1.7.0,
build 1.6.1 and isolated Hatchling 1.33.0. The build front end used the existing
development environment (pip 26.3.1); the new environments were provisioned with
the Debian pip 25.1.1 wheel. The first offline editable install was blocked
because the wheelhouse lacked Hatchling's editable-build dependency. Added the
locally cached `editables` 0.6 wheel to a separate candidate wheelhouse and reran
qualification. The active constraints have historical comments
that do not match `VALIDATION.md`'s old versions; the actual current pins were used
without editing those comments. No package index or external inference was used
for candidate testing and building.

### Exact candidate and inventory

Local bundle: `artifacts/el-release-01/v0.1.2rc1/` (ignored by Git). It contains
`RELEASE_MANIFEST_v0.1.2rc1.json`, `SHA256SUMS_v0.1.2rc1.txt`, the exact source
export, the sdist and wheel, a full source-file checksum list, dependency input
receipts, and the qualification log. The manifest binds the version to the
actual baseline revision and the **Git tree object** of the uncommitted candidate
snapshot; there is no final candidate commit ID. It records the offline build
inputs and SHA-256 digests of the payloads. The detached checksum list also covers
the manifest, excludes itself, and is verified with `sha256sum -c` from the bundle
directory. Generated receipts are outside the build inputs, so there is no
self-referential hash and the frozen source archive includes this report.

## Limits and review questions

Fail-closed persistence is technical unavailability, not a negative scientific
judgment. The exact historical artifact bindings and already installed
intermediate snapshots survive explicit reopening. An exception does not prove
rollback. The scope remains serial access, a single writer, and no compound
atomicity, crash durability, cryptographic integrity of live state, multi-writer
safety or semantic adjudication.

For review: confirm the source tree and detached receipts, and decide whether
to repeat the CI matrix against the candidate diff before approving a release.
No tag, GitHub release, Zenodo upload, PyPI publication, push or merge was performed.
