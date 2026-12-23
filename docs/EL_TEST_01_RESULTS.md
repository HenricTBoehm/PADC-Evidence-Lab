# EL-TEST-01 — Offline verification results

**Disposition: PASS for the tested invariants; ready for review.** The clean baseline
passed **24/24** tests. The expanded suite passed **46/46** (24 existing, 17 new
regressions, five exploratory cases), both against the checkout and against an installed
wheel. The live local stdio server exposed exactly the five documented MCP tools.
The persistence probes identified limits described below; none falsified a tested,
documented invariant. Hold functional changes and release pending review.

## Revision and scope

- Baseline: `bea141d71132daf09c78d2aff67e9abdab8df29d`, clean `main` matching local
  `origin/main`, with the work order and transfer note already merged. Compared to the
  transfer note's `ede57836` inspection point, the tracked diff contains those two
  documents and a constraints change.
- Final: local `test/el-test-01`, HEAD still at the baseline commit, with four new test
  modules and this results file in the working diff. No production code, existing tests,
  scientific protocol, dependency constraints, version or historical release/validation
  records were edited. No commit, tag, push or merge was performed.
- The [transfer note](EL_TEST_01_OFFLINE_TEST_EXPANSION.md) supplied the CSFP-02 patterns:
  immutable identity binding, single-input perturbations, capability inventory, persisted
  attempt receipts, and temporary-file fault injection followed by reload. Tests and
  fixtures were written locally; no upstream code was copied. New fixtures are synthetic
  and use pytest temporary directories. The MCP client starts local subprocesses with
  `PADC_EVIDENCE_STATE` pointing to the fixture state and uses stdio only. Package index
  access was limited to dependency provisioning; no external inference was run.

## Environment and command results

Debian 13.7 (`trixie`), Linux x86-64, CPython **3.13.5** (`/usr/bin/python3`;
Python 3.12 was not on `PATH`). Resolved in the dedicated development venv:

| Dependency | Version |
|---|---|
| MCP / mcp-types | 2.3.0 / 2.3.0 |
| Pydantic / pydantic-core | 2.14.1 / 2.50.1 |
| pytest / pluggy / AnyIO | 9.2.0 / 1.7.0 / 4.16.0 |
| build / Hatchling / pip | 1.6.1 / 1.33.0 / 26.3.1 |

Provisioning: `python3 -m venv` initially failed because Debian `ensurepip` was
unavailable, and system Python had no pip or pytest. System `compileall` succeeded;
system pytest collection could not start. Recreated the dedicated venv with
`--without-pip` and bootstrapped from the local Debian pip 25.1.1 wheel via `PYTHONPATH`.
The constrained editable install (`pip install pip hatchling -c constraints.txt -e
".[dev]"`) succeeded. A local wheelhouse was populated from that venv's
`pip freeze --exclude-editable` for offline verification of the built wheel.

The checkout pins pytest **9.2.0**, while the transfer note lists **9.1.1**.
The historical [validation record](../VALIDATION.md) lists pytest **9.0.2** and
Pydantic **2.13.4** for its v0.1.1.1 core run; its independent MCP/build result is for
**v0.1.1**. The local run uses the current constraints; ordinary CI uses unconstrained
`pip install -e ".[dev]"` on Python 3.10–3.13.

| Phase | Check | Verified result |
|---|---|---|
| Baseline, before edits | `python -m compileall -q src tests` | PASS, no output |
| Baseline | `python -m pytest --collect-only -o addopts=` | PASS, 24 items in four modules (`audit`: 4, `guards`: 8, `persistence`: 2, `provenance_hardening`: 10) |
| Baseline | `python -m pytest -ra` | PASS, 24 passed (0.15 s) |
| Final checkout | `python -m compileall -q src tests`; `python -m pytest --collect-only -qq` | PASS, compile clean; 46 collected in eight modules |
| Final checkout | `python -m pytest -ra` | PASS, 46 passed (4.12 s), zero failures/skips/xfails |
| Baseline and final | `python -m pip check` | PASS, no broken requirements |
| Package build | `PIP_NO_INDEX=1 python -m build --no-isolation --outdir /tmp/opencode/padc-el-test-01-dist` | PASS, built `padc_evidence_lab-0.1.1.1.tar.gz`, then `padc_evidence_lab-0.1.1.1-py3-none-any.whl` from the sdist |
| Clean wheel | New venv; `pip install --no-index --find-links <wheelhouse> <wheel>[dev] -r <resolved-versions>`; isolated import from `/tmp/opencode` | PASS, module loaded from the new venv's `site-packages`; `__version__` and installed metadata both `0.1.1.1` |
| Clean wheel | `python -I -m pytest -ra -o pythonpath= /absolute/path/to/PADC-Evidence-Lab/tests` from `/tmp/opencode` using the wheel venv | PASS, 46 passed (4.07 s), including the live MCP cases; source-tree `pythonpath` injection disabled |
| Unconstrained CI, Python matrix beyond local 3.13, and isolated build resolution | NOT RUN | Local verification used the constrained environment and preinstalled build dependencies |

The first expanded run returned **44 passed, 2 failed**: the new client tests used
wire aliases (`nextCursor` and `isError`) as Python attributes. Corrected the test code
to use MCP 2.3.0's Python fields (`next_cursor`, `is_error`, `structured_content`).
The assertions and server behavior under test were unchanged. Both live tests then
passed in isolation and in both complete suite runs.

The sdist rebuilt with this record includes it, and its wheel compared byte-for-byte
equal to the wheel used for the clean-install run. `git diff --check HEAD` passed;
the review diff contains only the four new test modules and this record.

## Traceability: baseline coverage

Pytest node IDs below are relative to `tests/`. Some cases inform more than one EL-ID.
All listed baseline cases passed.

| EL-ID | Baseline nodes and coverage |
|---|---|
| EL-01 | `test_guards.py::test_agent_cannot_reference_unknown_evidence`, `::test_supported_requires_current_evidence`, `::test_stale_evidence_rejected_after_source_revision`, `::test_partial_support_requires_conditions_and_preserves_them`: single IDs and explicit/absent conditions. |
| EL-02 | `test_provenance_hardening.py::test_partial_ingestion_cannot_establish_complete_text_review`, `::test_expected_surface_must_be_declared_not_inferred_from_ingested_pages`; `test_persistence.py::test_legacy_v010_state_loads_without_inheriting_completeness_authority`: missing pages/declarations and legacy state. |
| EL-03 | `test_provenance_hardening.py::test_new_review_cannot_revalidate_old_ns_assessment`, `::test_ne_binds_to_exact_missingness_record_and_is_not_revalidated_by_later_one`, `::test_closing_later_gap_changes_current_provenance_not_historical_admissibility`; `test_guards.py::test_ns_requires_review_for_exact_claim`, `::test_ne_rejected_after_complete_current_review`; `test_audit.py::test_ns_provenance_valid_without_evidence_object`: exact claim and artifact binding in memory. |
| EL-04 | `test_provenance_hardening.py::test_missingness_creation_is_idempotent_and_artifact_immutable`, `::test_missingness_claim_identity_uses_canonical_unicode_and_whitespace`: repeat creation and canonical claims in one store. |
| EL-05 | `test_audit.py::test_collection_filter_is_real`; `test_provenance_hardening.py::test_collection_membership_is_rebuilt_from_current_source_revision`; `test_persistence.py::test_legacy_v010_state_loads_without_inheriting_completeness_authority`: collection scoping, in-memory removal, legacy derived index ignored. |
| EL-06 | `test_provenance_hardening.py::test_semantic_queries_are_declared_but_not_misrepresented_as_executed`: unexecuted flag, no adapter and presence of two different hashes for one request. |
| EL-07 | `test_audit.py::test_rejected_attempt_is_recorded`, `::test_historical_admissibility_can_outlive_current_provenance`; `test_guards.py::test_confidence_does_not_override_missing_evidence`; `test_provenance_hardening.py::test_admissible_output_is_explicitly_a_proposal_not_adjudication`: audit and guard behavior in memory. |
| EL-08 | `test_guards.py::test_server_derives_page_locator`, `::test_agent_cannot_reference_unknown_evidence`: store/guard assertions only; no live tool inventory or request. |
| EL-09 | `test_persistence.py::test_persistent_state_roundtrip`, `::test_legacy_v010_state_loads_without_inheriting_completeness_authority`: normal and legacy reload; no write interruption or damaged-byte cases. |
| EL-10 | No pytest node. Baseline collection, compile and execution are recorded above. |

## Traceability: new regression cases

| EL-ID | New pytest nodes, synthetic fixtures and expected vs. actual result |
|---|---|
| EL-01 | `test_offline_bindings.py::test_mixed_evidence_cannot_borrow_authority[other-item-ITEM_ID_MISMATCH]` and `[old-revision-STALE_OR_INVALID_EVIDENCE]`: same text on the same page in two items and two revisions; valid ID first, invalid ID second. **PASS:** exact guard rejection, no supporting binding and unchanged mixed submission retained on reload. `::test_blank_conditions_do_not_qualify_for_partial_support`: current evidence with only whitespace conditions. **PASS:** `MISSING_CONDITIONS`. |
| EL-02 | `test_offline_surface.py::test_trusted_sparse_labels_require_exact_surface[sparse-match]` and `[extra-page]`: explicitly declared labels `1,12`, with an extra page `7` in the second case. **PASS:** only the exact match admits NS, exclusions remain explicit and the reloaded manifest binds the review. `::test_malformed_page_inputs_rejected_by_trusted_loader[non-object]`, `[zero-label]`, `[blank-page]`, `[non-text]`, and `::test_empty_page_map_cannot_create_declared_surface`: page JSON through the trusted loader, empty map through ingestion. **PASS:** invalid entries rejected by the loader; empty map creates neither source nor state file. |
| EL-03 | `test_offline_bindings.py::test_exact_historical_binding_survives_reload[NS]` and `[NE]`: two revisions and two accepted attempts for the same claim, using a complete or incomplete declared surface. **PASS:** attempts and complete artifact dumps retain exact distinct IDs; after reload both remain historically admissible, and only the later attempt has current provenance. |
| EL-04 | `test_offline_bindings.py::test_missingness_identity_preserves_original_timestamp_across_reload`: decomposed Unicode and irregular whitespace, then NFC and collapsed whitespace after reload. **PASS:** stable full serialized record including timestamp; a distinct claim with the same reason codes has a distinct claim hash and ID. |
| EL-05 | `test_offline_persistence_boundaries.py::test_reloaded_collection_cache_cannot_override_current_membership`: persist a move from `OLD` to `CURRENT`, replace only the serialized cache with `OLD`, reload. **PASS:** the audit record is scoped to `CURRENT`, `OLD` is unknown, and load does not rewrite the edited file. This is a core derived-state authority invariant. |
| EL-06 | `test_offline_surface.py::test_semantic_declaration_changes_contract_not_execution`: a second term occurs on page 3. **PASS:** declaring it changes the contract hash only; adding it as a lexical search changes both hashes and finds the page-3 evidence. Semantic execution remains false with no adapter, and all reviews round-trip. |
| EL-07 | `test_offline_mcp.py::test_stdio_matrix_keeps_attempts_and_separates_historical_from_current`: one accepted attempt and two identical high-confidence rejected submissions, then source revision and server restart. **PASS:** three distinct persisted receipts; matrix retains the original evidence ID and reports historical admissibility true/current provenance false for the accepted attempt. Rejections persist and every `adjudicated_status` is null. |
| EL-08 | `test_offline_mcp.py::test_stdio_tools_cannot_turn_proposal_fields_into_trusted_facts`: real `tools/list` yields exactly `list_sources`, `find_evidence`, `run_document_review`, `validate_evidence_assessment`, `build_evidence_matrix`. **PASS:** fabricated source revision, locator, excerpt, complete-surface/review and guard fields in S/NS proposals do not establish trusted facts. The RPC accepts the proposal shape; server guards return `UNKNOWN_EVIDENCE_ID` and `INCOMPLETE_OR_MISSING_DOCUMENT_REVIEW`. Source identity/completeness stay unchanged and the evidence, review and Missingness registries stay empty. |
| EL-10 | Compile, package, clean-wheel import and stdio results in the command table above. |

## EL-09 — Exploratory persistence findings

The nodes below characterize the current single-writer JSON implementation. Run
`python -m pytest -ra tests/test_offline_persistence_boundaries.py -k observed` for the
five minimal reproductions. **PASS** here means the recorded observation was
reproduced; it is not a durability or integrity claim.

| Pytest node in `test_offline_persistence_boundaries.py` | Synthetic perturbation and actual outcome |
|---|---|
| `test_observed_invalid_json_load_leaves_bytes_in_place[malformed]` and `[truncated]` | **PASS:** replace a fixture with non-JSON syntax, or remove its final brace. Construction raises `JSONDecodeError`; bytes are left as supplied. No silent repair. |
| `test_observed_page_byte_change_loads_but_invalidates_old_locator` | **PASS:** lowercase one byte in page text in otherwise valid JSON. The source loads with its stored text hash unchanged; the existing evidence object is still registered but the loader/locator combination reports it as no longer current when checked. No whole-state integrity check at load was demonstrated. |
| `test_observed_interrupted_write_retains_last_successful_disk_state[partial-write]` and `[replace]` | **PASS:** interrupt the temporary write after a prefix, or raise at `os.replace` after the temporary JSON is written. Both raise `OSError` while the live object already shows the new revision. Reload reads the previous state byte-for-byte; the partial or complete `.tmp` remains untouched. This does not establish power-loss recovery, rollback of in-memory changes, or multi-writer behavior. |

## Limitations and review questions

- **NOT RUN:** competing writers, system crashes/power loss, host isolation testing,
  live studies, and semantic adjudication. The deterministic text review is scoped
  to the declared page-indexed surface; structural admissibility does not establish
  semantic truth, PADC/DEA validity, or general production security.
- **Review:** Is caller guidance needed for a failed persistence operation, given the
  observed divergence between the live object and disk? Should orphaned temporary
  files or malformed state receive operator-facing diagnostics in a separate package?
  These observations are outside the advertised guarantees; no repair was attempted.
- **Review:** Confirm the ordinary CI matrix after reviewing the diff. At any future
  release, distinguish the new build and runtime evidence from the historical artifact
  records. Keep release metadata and archived validation results as they stand.
