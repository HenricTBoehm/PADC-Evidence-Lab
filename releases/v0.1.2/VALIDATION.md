# PADC Evidence Lab 0.1.2 — Final-version validation

**HARDENED REFERENCE PROTOTYPE — FREEZE CANDIDATE.** This is local verification
for an unpublished final-version package, pending technical and owner review.

## Evidence and scope

- [EL-RELEASE-01](../../docs/EL_RELEASE_01_RESULTS.md) and the [RC1 validation report](../v0.1.2rc1/VALIDATION.md)
  trace the historical 24-test report, the 46- and 54-test expansions, the 62-test
  hardening pass, and R01. The independent R01 reproduction showed that an unknown
  review ID could mask store unavailability; corrected `review_is_current()` uses
  the guarded lookup. This is separate from semantic adjudication.
- The merged RC1 qualification in PR #15 is byte-identical to the independently
  verified RC1 tree `d0b6004436cde0740fcb476a8fbc41e49570a549`. The RC1 bundle
  passed its detached checksum verification. The inspected [PR #15 CI run](https://github.com/HenricTBoehm/PADC-Evidence-Lab/actions/runs/51341127732)
  passed on Python 3.10–3.13 for RC1, not for the final-version diff.
- The clean merged checkout passed compilation and **63/63** tests before edits.
  Final runtime source differs from RC1 solely in `__version__`; package
  configuration differs solely in the distribution version, and tests are
  byte-identical.

## Final-version results

| Check | Result |
|---|---|
| Exact source export | Compilation and **63/63** tests passed. |
| Isolated package build | Fresh `padc_evidence_lab-0.1.2.tar.gz` and `padc_evidence_lab-0.1.2-py3-none-any.whl`; wheel built from the sdist offline. |
| Clean wheel install | Module and distribution report `0.1.2`; the package, store and server resolve to the fresh venv's `site-packages`. |
| Wheel outside checkout | **63/63** tests passed using the unpacked sdist's test files, with pytest source-path injection disabled. |
| Live MCP | All five full descriptors match live RC1 and the qualified RC1 descriptor receipt. Normal paths and real filesystem-write failure, unavailable follow-up calls, and explicit reopening passed via local stdio. |
| Historical and final inventories | Original v0.1.1.1 checksum list verifies against its tag; RC1 receipts still verify; final source and detached artifacts checked separately. |

Local environment: Debian 13.7 x86-64, Python 3.13.5, MCP and mcp-types 2.3.0,
Pydantic 2.14.1 and pydantic-core 2.50.1, pytest 9.2.0, AnyIO 4.16.0,
pluggy 1.7.0, build 1.6.1, Hatchling 1.33.0. All state fixtures were temporary
and synthetic. No external model call, publication or new final-version CI
matrix run was performed. See [EL-RELEASE-02](../../docs/EL_RELEASE_02_RESULTS.md)
for exact source binding, commands, and the final receipts.

The persistence scope remains serial, single-writer access. The evidence does not
establish compound atomicity, crash durability, cryptographic integrity of live
state, multi-writer safety, empirical PADC/DEA validation, or semantic adjudication.
