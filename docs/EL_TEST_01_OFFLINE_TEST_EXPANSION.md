# EL-TEST-01 — Offline test expansion and transfer note

**2026-12-23 | v0.1.0 | proposed engineering work package**

## Purpose and baseline

Transfer reusable testing patterns from the CSFP-02 diagnostic execution infrastructure into the Evidence Lab's own adversarial verification. This is not a port of a financial experiment or a comparative study runner. The Evidence Lab is a reference prototype for the separation of proposal, evidence, structural admissibility and adjudication.

Inspected Evidence Lab baseline: [ede57836](https://github.com/HenricTBoehm/PADC-Evidence-Lab/commit/ede57836fd55ef2ec86e2590b25561bd5d0303dc), version 0.1.1.1; see [README](../README.md), [architecture](../ARCHITECTURE.md) and [validation](../VALIDATION.md). Four existing pytest modules contain 24 test functions. The documented 24/24 result is historical, not a new execution on this baseline. The documented independent MCP/build check refers to v0.1.1, not the exact v0.1.1.1 artifact. Current constraints have changed since that historical result (Pydantic 2.14.1, pytest 9.1.1, MCP 2.3.0); record the actual resolved versions rather than silently equating them. Existing CI uses Python 3.10–3.13 and does not apply the constraints file; distinguish constrained and ordinary CI runs.

The target baseline remains a hardened reference prototype / freeze candidate. Keep architecture, current release metadata and prior validation records unchanged in EL-TEST-01.

## Source and transfer disposition

Inspected public engineering source at FinRule-Bench commit [25ed375d](https://github.com/HenricTBoehm/FinRule-Bench/tree/25ed375dcdec814022dc6109e32360329935c4d6):
- [Offline verification](https://github.com/HenricTBoehm/FinRule-Bench/blob/25ed375dcdec814022dc6109e32360329935c4d6/research/csfp02_diagnostic_api/OFFLINE_VERIFICATION.md)
- [Synthetic fault/recovery tests](https://github.com/HenricTBoehm/FinRule-Bench/blob/25ed375dcdec814022dc6109e32360329935c4d6/research/csfp02_diagnostic_api/test_diagnostic_client.py)
- [Controlled recovery](https://github.com/HenricTBoehm/FinRule-Bench/blob/25ed375dcdec814022dc6109e32360329935c4d6/research/csfp02_diagnostic_api/RECOVERY.md)

The diagnostic test source defines 46 test methods. This is a source inventory, not a claim that the tests were rerun or that Evidence Lab inherits their guarantees. Use independently written synthetic fixtures and the general test patterns. No upstream code has been copied. Any later verbatim reuse must establish license and attribution at the pinned revision and document the modification.

| CSFP-02 pattern | Evidence Lab adaptation | Disposition |
|---|---|---|
| Exact immutable input/identity bindings | Change one source, review, evidence or missingness field at a time; ensure old assessments keep their original binding and historical admissibility | Core regression |
| Input allowlist / no hidden payload | Exercise MCP tool inventory and proposal schema; distinguish schema rejection from ignored untrusted fields that cannot affect server facts | Core regression + runtime smoke |
| No retry/replacement of started work | Persist each submitted assessment including rejection, reload and inspect history; do not assume repeated assessment submission is idempotent | Core regression; exactly-once execution not required |
| Hash/serialization checking | Round-trip canonical identities, declared vs executed review hashes, page/manifest metadata; report tampering behavior separately | Core regression and exploratory boundary |
| Fault injection and durable-state checks | Fail a temporary write or replace using monkeypatch; inspect whether last successful on-disk state survives; distinguish in-memory mutation from persistence | Exploratory boundary, not a durability guarantee |
| Synthetic no-network transport | Use local server/stdio or mock seams and temporary sources only; no model, external data, or provider token | Core condition |
| Independent completion receipts | Record commit, Python/dependencies, commands, actual test outcome, skips, build/runtime checks and limits | Handoff requirement |
| Approval/authorization, anti-replay, budget, recovery registries | Appropriate to a separately governed experiment runner, not current Evidence Lab capabilities | Out of scope |

## Proposed test register

Before adding tests, inspect existing assertions and avoid duplicated cases unless parametrization adds a meaningful boundary. For each new test record its ID, governing invariant, fixture, expected result and actual result.

| ID | Test family (synthetic only) | Expected disposition |
|---|---|---|
| EL-01 | Evidence IDs from another item, prior source revision, mixed valid/invalid set; P without required conditions | Reject any proposal lacking required current, correctly scoped trusted evidence; preserve rejection record |
| EL-02 | Missing/extra/sparse pages; trusted explicit page labels versus inferred page keys; declared exclusions; empty or malformed inputs at ingestion boundary | Incomplete surface cannot establish NS completeness; malformed input must not manufacture completeness. Classify unspecified behaviors separately |
| EL-03 | Exact NS review and NE missingness binding across re-ingestion, later review/record and process reload | No silent substitution; historical admissibility is preserved and current provenance is recomputed |
| EL-04 | Missingness repeated creation before/after reload; representation variants (NFC, whitespace) and distinct claims | Same stable ID implies identical serialized artifact including timestamp; no assertion of broader semantic equivalence |
| EL-05 | Collection index stale/modified in a synthetic persisted state; Current SourceRecord membership changes | Derived index cannot override authoritative current membership |
| EL-06 | Change declaration only (semantic query) vs actual review trace; check executed flags and both hashes | No declaration masquerades as execution; preserve separation of contract, actual trace and semantic adjudication |
| EL-07 | Accepted and rejected attempts across persistent round trips; confidence cannot create evidence; evidence matrix reflects historical and current fields separately | Preserve attempts and bindings; no adjudicated status created by structural guards |
| EL-08 | Exact five MCP tools in actual local stdio session, including forbidden ingestion/direct artifact creation; synthetic request carrying fabricated source/locator/guard fields | Agent cannot create trusted facts through MCP. Schema-level rejection or lack of any authority effect must be demonstrated; static inspection alone is insufficient |
| EL-09 | Invalid/truncated state JSON, synthetic byte alteration, injected write/replace failure and restart; optionally isolated competing writers only if useful | Characterize and report observed boundary, not a requirement for cryptographic integrity, crash recovery or multi-user safety. No silent repair, no real data touched |
| EL-10 | Compile; constrained install and actual dependency reporting; wheel/sdist; clean wheel import/version and local stdio smoke if available | Separate result for each check; blocked/skipped is not PASS |

EL-01–08 verify advertised invariants where applicable, with existing coverage recorded rather than reimplemented. EL-09 is explicitly exploratory: distinguish an actual violation of an existing documented invariant from an unsupported guarantee. Avoid asserting security properties not promised by the current JSON store or MCP capability boundary. If a counterexample violates a declared invariant, retain a minimal reproducible fixture and a failing regression or separately documented reproducer; obtain scope approval before production fixes or release changes. Do not mask failures using broad exceptions, xfail, skip or weakened assertions.

## Test environment and acceptance

Debian with Python 3.12 is the preferred local starting point; preserve the supported matrix. Use temporary directories, explicitly set a synthetic PADC_EVIDENCE_STATE before server import or subprocess launch, and do not touch the user's existing state. Run preflight and tests without inference/remote calls; dependency provisioning may use the normal package index in a separate step if necessary.

```bash
git status --short
git rev-parse HEAD
python --version
python -m pip show mcp pydantic pytest build
python -m compileall -q src tests
python -m pytest --collect-only
python -m pytest -ra
python -m build
```

Runtime MCP smoke uses only local stdio and an isolated synthetic state. If dependencies are absent, document BLOCKED; do not report a static substitute as a runtime PASS. Use CI for the supported Python matrix after a reviewed patch. Test results are scoped to exact source and environment, do not establish semantic truth, scientific comparative advantage or production security.

## Handoff and disposition

- Baseline evidence: public source and existing documented validation record inspected; no new tests executed in preparing this note.
- Deliverable: focused pytest additions, synthetic fixtures, reproducible test and environment record, and a traceability table (EL-ID, invariant, test node ID, baseline coverage, actual outcome).
- Limitations: no semantic adjudication, no claim of OS isolation, cryptographic append-only storage, concurrency safety, or empirical PADC/DEA validity. No confidential corpus, reference key, prompts containing private data, model outputs, experimental approvals or credentials belong in this public repository.
- Open: revalidate exact runtime/build; determine which adverse-state behaviors are actual invariant violations; decide future hardening separately.
- Recommended disposition: GO for offline test development only; HOLD production changes and any new release until results are reviewed. Keep historical release, checksums and test record intact. A separate experimental runner and its approvals remain outside the Evidence Lab.

See [OpenCode task](OPENCODE_EL_TEST_01.md).
