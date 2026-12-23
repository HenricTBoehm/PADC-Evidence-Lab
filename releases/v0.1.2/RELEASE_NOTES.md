# PADC Evidence Lab 0.1.2 — Release notes

**HARDENED REFERENCE PROTOTYPE — FREEZE CANDIDATE**

Final-version artifacts prepared locally for technical and owner review.
Publication and release authorization are pending. This package finalizes the
version and documentation of [qualified RC1](../v0.1.2rc1/RELEASE_NOTES.md);
there are no implementation or test changes beyond the package version.

- A failed persistent mutation/write invalidates that store instance. The first
  failure preserves the original exception; later authoritative operations raise
  `EvidenceStoreUnavailableError`. MCP reports a technical error without a
  scientific judgment or assessment receipt. R01 ensures that unknown review IDs
  return `False` only on a usable store; an invalidated store raises unavailability.
- Recovery requires an explicit new store instance (or MCP restart) using the
  primary JSON file and existing load checks. There is no automatic retry or
  promotion of temporary files. An error does not imply rollback: a replacement
  may precede acknowledgment, and earlier successful intermediate review or NE
  writes remain in the primary snapshot.
- Exact evidence, review and Missingness bindings remain intact. Historical
  admissibility stays fixed, current provenance follows the active source revision,
  and stable Missingness IDs retain the original artifact and timestamp.
- The five MCP tools, status semantics and trusted page-extraction subprotocol
  `0.1.1` are unchanged. Structural admissibility is distinct from adjudication.

The persistence scope is **serial access with one writer per state file**. This
prototype does not provide compound atomicity, crash durability, cryptographic
integrity of live state, multi-writer safety, empirical PADC/DEA validation, or
semantic adjudication.

See the [v0.1.2 validation report](VALIDATION.md) and
[final preparation record](../../docs/EL_RELEASE_02_RESULTS.md). The
[historical v0.1.1.1 records](../v0.1.1.1/README.md) and
[RC1 validation](../v0.1.2rc1/VALIDATION.md) retain their original scope.
