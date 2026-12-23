# PADC Evidence Lab 0.1.2rc1 — Candidate release notes

**Unpublished release candidate for technical and owner review.** This candidate
packages the reviewed EL-TEST-01, EL-PERSIST-01, and EL-PERSIST-02 work, including
R01. It introduces no functional changes beyond the merged implementation.

- A failed persistent mutation/write invalidates that store instance. The first
  failure retains its original exception; later authoritative calls raise
  `EvidenceStoreUnavailableError`. MCP reports a technical error without an
  epistemic judgment or synthetic assessment receipt. An unknown review ID remains
  `False` on a healthy store and cannot bypass unavailability on a failed store.
- Explicitly reopen using the primary JSON file and existing load checks. Reopening
  does not promote `.tmp` files or retry operations. An exception is not evidence
  of rollback: a replacement can precede its acknowledgment. Earlier successful
  evidence writes during a review, and a successful Missingness write before a
  failed NE receipt write, remain in the primary snapshot.
- Existing exact evidence, review and Missingness bindings remain intact.
  Historical admissibility and receipts are unchanged; current provenance remains
  relative to the active trusted revision. Stable Missingness IDs retain the
  original artifact and timestamp.
- The five MCP tools, scientific status semantics, and trusted page-extraction
  subprotocol `0.1.1` are unchanged. Structural admissibility is distinct from
  semantic adjudication.

The persistence scope is serial access and one writer per state file. The
candidate offers no compound atomicity, crash durability, cryptographic integrity
of persisted state, multi-writer safety, or semantic adjudication. This
qualification is not empirical PADC/DEA validation or production certification.

See [candidate validation](VALIDATION.md) and the [qualification record](../../docs/EL_RELEASE_01_RESULTS.md).
The [v0.1.1.1 historical records](../v0.1.1.1/README.md) remain separate.
