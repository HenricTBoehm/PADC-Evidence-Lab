# EL-PERSIST-01 — Transactional persistence qualification

**Disposition: characterization complete; production fix pending owner review.**
The merged baseline passed **46/46** tests; the expanded suite passed **54/54**.
The live store can make guard decisions using mutations that a fresh store cannot
see. A later successful write can persist those mutations. Conversely, an exception
after a successful replacement can leave the attempted record fully present on disk.
The tests reproduce these behaviors; they do not qualify the store as transactional.

## Baseline and scope

- Clean baseline: `b193d4471566203cbb26cf0042c806c6b10eab17` (merge of EL-TEST-01),
  on local branch `research/el-persist-01`, matching local `main` and `origin/main`.
  The working diff adds this record and one exploratory test module; no production
  code, existing tests, frozen specifications, version metadata or historical
  validation records were edited.
- Debian 13.7, CPython 3.13.5, MCP 2.3.0, Pydantic 2.14.1, pytest 9.2.0 and AnyIO
  4.16.0. Reused the constrained editable environment from
  [EL-TEST-01](EL_TEST_01_RESULTS.md); `pip check` found no broken requirements.
- Faults were injected only against synthetic `tmp_path` state. Tests call the
  store and guards directly, mirroring the MCP assessment tool's validate-then-record
  sequence for NE. The merged stdio smoke tests ran in the full suite. No MCP
  transport fault, external inference, package provisioning or release action was run.

## Mutation and persistence boundaries

The [store](../src/padc_evidence_lab/evidence_store.py) changes its live containers
before calling `_persist`. For a path-backed store, `_persist` creates the parent
directory if needed, serializes **all** current state, writes `<state>.tmp`, then
calls `os.replace` on the primary file. It has no rollback, invalidation, or
confirmation step. With no state path, persistence is a no-op by design.

| Operation | Live mutation and write boundary |
|---|---|
| `ingest_source` ([store:215](../src/padc_evidence_lab/evidence_store.py#L215)) | Inserts the source revision (including its manifest), moves the item's current pointer, rebuilds collection membership, then writes once. Trusted CLI uses this path out of band. |
| `find_evidence` ([store:323](../src/padc_evidence_lab/evidence_store.py#L323)) | Inserts or replaces each matched evidence entry, then writes once for a nonempty result. Missing source, unusable query or no matches do not write. |
| `run_document_review` ([store:422](../src/padc_evidence_lab/evidence_store.py#L422)) | Calls `find_evidence` for each effective lexical term. Each matching lookup can write its own snapshot. Inserts the review and writes again after traversal; no review is created for an unknown source. A failed operation may therefore have already committed evidence. |
| `create_missingness_record` ([store:597](../src/padc_evidence_lab/evidence_store.py#L597)) | Creates and timestamps a new deterministic-ID record, inserts it, then writes once. Reuse of the same ID returns the existing record without writing; no evaluability gap means no insert. The [NE guard](../src/padc_evidence_lab/guards.py#L37) can invoke this operation before returning its result. |
| `record_assessment` ([store:699](../src/padc_evidence_lab/evidence_store.py#L699)) | Creates a receipt with a new ID and timestamp, appends it, then writes once for either an admitted or rejected attempt. The [MCP assessment tool](../src/padc_evidence_lab/server.py#L63) validates first; a new NE Missingness artifact and its assessment can require two writes. |
| Startup and reads | Construction loads only the primary file when present and rebuilds collections from current `SourceRecord`s. Load, source listing, provenance evaluation and matrix building do not write. Collection rebuild has no independent commit. |

## Reproducible findings

Run `python -m pytest -ra -v tests/test_offline_transaction_boundaries.py` for
the eight new cases. The node names below are in that module unless stated
otherwise. **PASS** means the observation was reproduced; it is not acceptance of
the current behavior as an invariant.

| Boundary / node | Observed outcome |
|---|---|
| Ingestion — `test_observed_failed_ingest_changes_current_provenance_only_in_live_store` | A refused replacement leaves the old source on disk but the new revision and collection live. The same S proposal is denied as stale live and admitted after reload. The exact previously admitted receipt is unchanged in both views; its current provenance differs. |
| Evidence — `test_observed_evidence_from_failed_write_can_authorize_live_guard` | An evidence ID found by inspecting the **test candidate** supports S in the live guard, while reload reports `UNKNOWN_EVIDENCE_ID`. The failed lookup itself returned no ID. |
| Review — `test_observed_failed_review_leaves_committed_evidence_and_live_only_review` | One evidence write succeeds before the review write fails. The evidence survives reload. The live guard admits NS with the exact live-only review ID; after reload it reports `INCOMPLETE_OR_MISSING_DOCUMENT_REVIEW`. |
| NE — `test_observed_ne_missingness_and_assessment_have_separate_write_boundaries[missingness]` | A new Missingness insert fails to persist. Repeating the guard alone still admits NE with that same live-only artifact while the write fault is active; it does not retry the write. Recording the later result carries the original artifact (including its timestamp) into the next snapshot. |
| NE — same node `[assessment]` | Missingness replacement succeeds before receipt replacement fails. The exact artifact is present after reload, but the admissible receipt is visible only in the live audit list. |
| Assessment — `test_observed_assessment_exception_does_not_identify_commit_outcome[replace-refused]` | A rejected receipt stays live but is absent on reload; the full candidate stays as `.tmp`. A later successful evidence search on the same live store also persists that rejected receipt, without resubmitting its proposal. The assessment list does not feed the structural guards directly. |
| Assessment — same node `[ack-lost]` | The shim performs the real replacement and then raises before the caller receives a receipt. The same `OSError` as above now leaves the exact rejected receipt on disk and no `.tmp`. Resubmission after reopening makes a distinct receipt. This is a local acknowledgment-loss model, not an observed MCP transport error. |
| Orphan with no primary — `test_observed_restart_ignores_complete_orphan_without_primary_file` | A failed first write leaves a complete `.tmp`; reopening sees an empty store and leaves the orphan untouched. A subsequent write from that reopened store overwrites the temporary file and commits only the fresh source. |
| Earlier EL-TEST-01 — `test_offline_persistence_boundaries.py::test_observed_interrupted_write_retains_last_successful_disk_state[partial-write]` and `[replace]` | Before replacement, an injected partial temporary write leaves truncated `.tmp`; a refused replacement leaves full `.tmp`. When a primary file exists, restart uses the last primary in both cases and does not repair or promote the orphan. |

The prior primary survives a **known pre-replacement failure of that write**. A
compound operation can nonetheless have completed earlier replacements. Once
replacement succeeds, local reload can see the new primary even if the caller got
an error or no acknowledgment. An exception by itself says neither which snapshot
is present nor whether retry would record a second attempt.

No power-loss, OS crash, filesystem-specific recovery or competing writers were
tested. The write path does not sync the temporary file and containing directory
for durability, and has no writer lock or generation check. Normal restart against
an intact primary is the only restart model exercised here. The fixed temporary
name is not a transaction log or reliable recovery record.

## Proposed invariants for an owner-approved fix

1. **One authoritative snapshot for guards and audit.** In persistent mode,
   decisions visible outside a pending operation must use committed state.
   Staged or abandoned inputs must not become current evidence, review,
   Missingness, provenance, or collection membership, or ride along in an
   unrelated later write.
2. **Choose the unit of commit explicitly.** For operation-level atomicity, stage
   all lexical evidence and its review together, and stage any new NE Missingness
   with the assessment receipt. A successful result becomes visible only after
   that snapshot is installed. If retaining today's independently committed
   derived artifacts instead, document that scope and preserve them when a later
   write in the same call fails.
3. **Preserve committed identity and history.** Keep exact artifact IDs and contents
   (including Missingness `created_at`), receipt IDs, historical admissibility,
   and bound provenance IDs. Recompute current provenance and collections from the
   chosen committed snapshot, without rewriting historical receipts or adjudicating
   proposals. An acknowledged rejected proposal is still an audit receipt.
4. **Distinguish known no-commit, known commit and unknown outcome.** If the
   outcome cannot be established, stop serving authoritative reads, guards and
   writes from that store until it is reconciled or reopened from a validated
   primary. Do not equate transport/application errors with rollback, automatically
   resubmit an assessment, or promote `.tmp` based on its presence.

## Competing implementation options

These are design assessments. No implementation or performance benchmark was run.

| Option | Identity, history and provenance | Complexity and runtime burden |
|---|---|---|
| **Transactional copy-on-write** | Prepare a private candidate from the committed snapshot. Use the candidate inside the operation, publish after confirmed replacement, and retain every committed record and content/timestamp exactly. Stage compound operations to prevent intermediate evidence/Missingness commits. If replacement outcome is uncertain, block use and reconcile; a private candidate alone does not close the acknowledgment gap. | Largest change: route nested calls and guard/receipt recording through one boundary, prevent shared mutable values from leaking, and publish coherently. Copying touched containers adds memory/CPU; avoid deep-copying all historical artifacts if safe. Batching saves full-state serialization and replacement for nested writes (review: up to one per matching lexical term plus one; NE with new Missingness: two to one). |
| **Rollback for known no-commit** | Restore the previous live state **of that write**: both current-source maps and derived collections, overwritten registry entries, and any appended receipt. Preserve earlier confirmed writes by compound operations. Never restore an older live snapshot on an uncertain or confirmed replacement; doing so could hide a committed receipt or let a committed Missingness ID be recreated with a different timestamp. | Potentially less copying with targeted undo, but every mutation and overwrite needs complete compensation, including failures before `_persist` and nested writes. Must prevent reads of the staging mutations. Retains the current write frequency unless combined with batching. Reasonable only with a precise known-outcome boundary and adequate coverage. |
| **Fail-closed invalidation** | On a write error, mark or discard the live store; reject further authority-bearing reads/guards/writes until a fresh store validates the primary. This preserves the history actually installed and prevents accidental later persistence. Earlier completed nested writes remain visible. A failed operation can still have committed, and fresh assessment submission remains a distinct attempt. | Smallest containment surface if enforced centrally, including no-write paths (e.g. Missingness reuse, matrix and guard reads). Little normal-path cost; on fault, availability is interrupted and full load/validation costs recur. Conservative invalidation also stops service after some known no-commit failures. |

**Recommendation:** review fail-closed invalidation as the first containment change,
without automatic retry. If the owner requires all-or-nothing behavior for review
and NE submission, choose a single staged snapshot per operation with fail-closed
handling of uncertain replacement. Do not choose rollback alone for ambiguous
outcomes. Decide separately whether receipt reconciliation, operator diagnostics
for orphans, power-loss durability, or multi-writer support are required; none is
provided by this qualification. When changing behavior, retain the fault scenarios
and replace the exploratory expectations with the approved invariants under review.

## Verification

| Check | Result |
|---|---|
| Baseline `python -m compileall -q src tests`; `python -m pytest --collect-only -qq`; `python -m pytest -ra` | PASS — compile clean, 46 collected and 46 passed (4.12 s). |
| Focused characterization | PASS — 8 passed (0.22 s). |
| Final `python -m compileall -q src tests`; `python -m pytest --collect-only -qq`; `python -m pytest -ra` | PASS — compile clean, 54 collected and 54 passed (4.09 s), including the existing live stdio tests; no failures or skips. |
| Builds, Python CI matrix, and production changes | NOT RUN — this phase qualifies behavior using the merged checkout and the local offline suite. |
