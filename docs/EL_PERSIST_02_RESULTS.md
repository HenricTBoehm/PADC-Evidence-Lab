# EL-PERSIST-02 — Fail-closed persistence hardening

**Disposition: implementation and offline verification complete; ready for owner
review.** The merged baseline passed **54/54** tests. The hardened checkout and
the freshly installed wheel each passed **62/62**, including live stdio MCP
verification. No unmet invariant was found for serial use of a persistent store.

## Revision and change scope

The clean baseline was `66a11dfdc35a23daf8a6ed9504d73341fb069335` (merge of
EL-PERSIST-01), matching local `main` and `origin/main`. The current branch is
`feature/el-persist-02` at that commit, with the following uncommitted changes:

| File | Change |
|---|---|
| `src/padc_evidence_lab/evidence_store.py` | Adds `EvidenceStoreUnavailableError`, a latched health check, and one shared boundary for live mutation and persistence. |
| `src/padc_evidence_lab/server.py` | Maps an already-invalidated store to an explicit MCP tool error, retaining the existing five tool signatures and schemas. |
| `tests/test_offline_transaction_boundaries.py` | Retains the eight EL-PERSIST-01 fault scenarios; replaces the live-state observations superseded by fail-closed behavior. |
| `tests/test_offline_persistence_boundaries.py` | Updates the two EL-TEST-01 interrupted-write expectations while retaining the disk, orphan and restart assertions. |
| `tests/test_offline_store_availability.py` | Covers additional failure phases, original exception chaining, all public authority paths and preservation across explicit reopening. |
| `tests/test_offline_mcp.py` | Adds a real local stdio write failure and restart test; leaves the existing successful runtime cases intact. |
| `ARCHITECTURE.md`, this record | Documents the unreleased behavior, recovery boundary and limitations separately from historical evidence. |

`README.md`, `VALIDATION.md`, prior results, release manifests, checksums, release
notes, dependencies and version metadata were left unchanged. This branch is a
development snapshot, not the historical release artifact named in those records.
All fault fixtures used temporary synthetic data; no external model calls, push,
merge, tag or release were performed.

## Before and after

| Boundary | Before ([EL-PERSIST-01](EL_PERSIST_01_RESULTS.md)) | After |
|---|---|---|
| Failure after live mutation or during persistence | Violated memory/disk agreement while the old instance remained usable. | Invalidation is latched before the original exception propagates, including interruption. A subsequent authoritative call raises `EvidenceStoreUnavailableError` chained to the first cause. Errors before any live edit (such as invalid page input) do not latch the store. |
| Subsequent reads, guard evaluation and writes | Guards could rely on unpersisted evidence, reviews or Missingness; later writes could publish abandoned state. | Reads and writes stop on the failed instance, including absent sources, empty evidence sets, Missingness cache hits, collection queries, matrix reads and repeated submissions. No semantic rejection, admissibility result or synthetic receipt is produced. |
| Commit outcome and recovery | An exception could leave either the prior snapshot or a newly installed one; `.tmp` was ignored by load. | Replacement order and load rules are unchanged. Reopen using a new instance and the primary file; no inferred rollback, automatic retry, or promotion of `.tmp`. The failed instance stays closed after the original fault is removed and after another instance opens. |
| Intermediate commits and historical records | Earlier writes within review and NE submission could survive later failure. | Earlier writes still survive. Reopen preserves the exact artifacts and timestamps, historical provenance bindings, admissibility and receipts in the primary snapshot. |
| MCP | Unexpected exceptions were returned as technical tool errors; later calls could still read the failed store. | The triggering exception remains the original causal failure; MCP 2.3.0 logs it and returns its generic tool execution error. Later calls return an explicit unavailability tool error. Both have `is_error=True` and no structured result. |

### Design rationale

`_persisting_mutation()` wraps each live edit and its existing snapshot write.
That placement covers partially applied ingestion (including collection rebuild),
snapshot preparation, encoding, parent-directory preparation, temporary writes,
replacement and an exception raised after replacement. Evidence search builds its
result list before inserting it under the same boundary. A bare re-raise preserves
the triggering exception; the first cause is retained for later unavailable calls.
The store does not decide which snapshot was installed.

Health checks cover primitive reads and any entry point that can otherwise return
without calling them. Guard evaluation reaches the guarded source read before
making a decision; matrices reach guarded collection access before processing any
rows. Review and NE invoke the same boundary for each existing intermediate write.
Tool error translation stays in the server layer, so persistence and guards do not
depend on MCP error types and no registration or scientific guard logic changes.

## Fault cases and changes to prior expectations

The [historical EL-PERSIST-01 record](EL_PERSIST_01_RESULTS.md#reproducible-findings)
preserves the original `test_observed_*` node IDs and behaviors.

| Prior scenario | Current regression and observed result |
|---|---|
| Failed source revision | `test_failed_ingest_leaves_committed_assessment_and_provenance_intact`: live collection, provenance and guard results are blocked. Reopening retains the original membership, evidence ID, receipt and valid provenance. |
| Failed evidence write | `test_failed_evidence_write_cannot_supply_a_live_guard`: the candidate ID is inspected only in test state; the failed instance cannot provide evidence or a guard judgment. Reopening still rejects it as unknown. |
| Review write after successful evidence write | `test_failed_review_preserves_earlier_evidence_write_without_serving_a_review`: no live review or NS judgment; the exact successfully written evidence survives reopen and the uncommitted review does not. |
| NE fails writing new Missingness | `test_failed_ne_submission_preserves_only_successful_intermediate_writes[missingness]`: cached/live-only Missingness cannot make retry of the guard succeed; neither artifact nor receipt is loaded. |
| NE fails writing receipt after Missingness | Same node `[assessment]`: the live audit and cached path are blocked. The exact Missingness dump, including timestamp, survives reload and reuse, without the uncommitted receipt. |
| Assessment replacement refused | `test_assessment_exception_closes_store_regardless_of_commit_outcome[replace-refused]`: subsequent evidence search cannot carry along the abandoned receipt. Explicit reopen ignores the orphan and a separate successful search does not persist the receipt. |
| Assessment replacement succeeds before simulated acknowledgment loss | Same node `[ack-lost]`: the failed instance is closed even though reload finds the original rejected receipt. Deliberate resubmission on a new instance creates a distinct ID and preserves the earlier receipt. |
| Complete orphan with no primary | `test_explicit_reopen_ignores_complete_orphan_without_primary_file`: added live unavailability assertion; explicit reopen still sees an empty state and leaves the orphan untouched until a later new write. |
| EL-TEST-01 partial temporary write and refused replacement | `test_interrupted_write_closes_live_store_and_retains_successful_disk_state[partial-write]` and `[replace]`: no live-only revision is served. Both cases preserve the prior primary and leave the partial or complete orphan in place on restart. |

The additional fault-phase test injects parent-directory preparation, snapshot
preparation, JSON serialization, collection rebuild after partial live ingestion,
and interruption at replacement. It checks the original causal exception and
unchanged primary on explicit reopen. The authority-entry test removes the write
fault before exercising blocked reads/writes, cached and empty-input paths, and
attempted reinitialization of the old instance. It compares committed source,
evidence, review, Missingness and assessment records after reopen. A separate
ordinary validation error confirms an unmodified store stays usable.

In the stdio test, a directory at the temporary path causes a real child-process
write failure during NE assessment. Removing it still leaves all five tools
unavailable in that session. A fresh server reads the original state and an empty
audit matrix. The harness uses no production fault-injection interface.

## Verification

Debian 13.7 x86-64, CPython **3.13.5**. The reused constrained development
environment resolved MCP and mcp-types **2.3.0**, Pydantic **2.14.1** with
pydantic-core **2.50.1**, pytest **9.2.0**, pluggy **1.7.0**, AnyIO **4.16.0**,
build **1.6.1**, Hatchling **1.33.0**, and pip **26.3.1**. The fresh wheel
environment used the same resolved dependency set, with the local Debian pip
**25.1.1** wheel used to install/check it. Provisioning used the existing offline
wheelhouse; no package index was needed.

| Check | Result |
|---|---|
| Baseline `python -m compileall -q src tests`; `python -m pytest --collect-only -qq`; `python -m pytest -ra` | PASS — compile clean, 54 collected and passed (4.11 s). |
| Tests first: targeted suite against unmodified production code | 17 failed, 7 passed. Sixteen lacked the new store latch; the wire probe also showed that MCP deliberately hides the triggering filesystem path. The probe now asserts the observed generic first error and independently requires the explicit subsequent errors and clean restart. |
| Targeted suite after hardening | PASS — 24 passed (6.28 s). |
| Final checkout compile, collection and `python -m pytest -ra` | PASS — compile clean, 62 collected and passed (6.39 s); no skips or xfails. |
| `PIP_NO_INDEX=1 PIP_FIND_LINKS=<wheelhouse> python -m build --outdir /tmp/opencode/padc-el-persist-02-dist` | PASS — isolated build with Hatchling 1.33.0; created `padc_evidence_lab-0.1.1.1.tar.gz` and built `padc_evidence_lab-0.1.1.1-py3-none-any.whl` from the sdist. |
| Fresh venv, offline wheel install; `python -I` imports from `/tmp/opencode` | PASS — installed version and `__version__` both `0.1.1.1`; store and server resolve to wheel `site-packages`. The first import command omitted the synthetic state environment variable and failed its assertion; the explicit temp-state retry passed. |
| Fresh wheel: `python -I -m pytest -ra -o pythonpath= /absolute/path/to/PADC-Evidence-Lab/tests` from `/tmp/opencode` | PASS — 62 passed (6.52 s), including normal and failed stdio paths; checkout source-path injection disabled. |
| `pip check`; live tool schema comparison | PASS — no broken requirements in either environment. The full five-tool descriptors (including input/output schemas) match the prior wheel whose production source and package configuration match the merged baseline. |
| Other Python versions, concurrency, power loss, actual transport acknowledgment loss | NOT RUN — the acknowledgment-loss case injects inside replacement; an error solely at the transport after the store returned is not observed by the store. |

## Limitations and review questions

- The supported scope is **one writer per file and serial operations**. The store
  still edits live state before persistence; overlapping operations or references
  already delivered to callers are outside the latch. This does not add locking,
  isolated snapshots, disk synchronization, power-loss guarantees, or
  cryptographic validation of the persisted state.
- Preserve the existing review and NE write boundaries for this fix. If a future
  work package requires whole-operation atomicity or receipt reconciliation after
  a transport loss, define those requirements separately; assessment resubmission
  currently records a distinct attempt.
- Recommend owner review of this containment patch and running the supported CI
  matrix after review. Hold release and version changes. Consider a separate
  review of operator diagnostics for orphans and of a restart/reconciliation
  workflow if availability requirements warrant it.

## Independent review correction — EL-PERSIST-02-R01 (PR #14)

The independent review placed the original patch on hold despite the **62/62**
pass and the reported **4/4** CI matrix pass (Python 3.10–3.13). The
counterexample qualifies the original disposition above: in reviewed commit
`f7da08b`, `review_is_current()` read the registry directly and returned `False`
for an unknown review ID before checking whether the store was usable. A known
review ID reached the guarded source read, so the existing regression covered
only that path. The negative result for an unknown ID masked technical
unavailability.

The focused regression reproduces the failure with a synthetic temporary-write
error. `review_is_current()` now uses the guarded `get_review()` lookup. Unknown
IDs still return `False` on a healthy or explicitly reopened store; on the failed
instance the call raises `EvidenceStoreUnavailableError` with the original
persistence exception as `__cause__`. The authority-entry regression now covers
unknown evidence, review and Missingness IDs through the getters and currentness
checks, as well as an empty evidence set and a set containing an unknown ID.
Every tested failure retains the original cause. Inspection of the other public
authority paths, including guards and matrices, found no equivalent early-return
bypass under serial access.

| R01 check | Result |
|---|---|
| Before correction, focused unknown-review and authority-entry tests | **FAIL reproduced:** both failed because the unavailable error was not raised. |
| After correction, `python -m pytest -ra tests/test_offline_store_availability.py` | **PASS:** 8 passed. |
| After correction, `python -m compileall -q src tests` and `python -m pytest -ra` | **PASS:** compilation clean and 63 passed on Python 3.13.5, including live stdio tests. |
| Live MCP tool descriptor comparison against the pre-R01 wheel | **PASS:** all five tool descriptors, including input and output schemas, match. |

The Python 3.10–3.13 CI result above applies to the reviewed revision; the full
matrix was not rerun for R01. Version metadata and historical records are
unchanged. Disposition: **ready for focused re-review**; hold merge and release.
