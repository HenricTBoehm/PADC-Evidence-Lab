# Historical v0.1.1.1 records

The archival layout for EL-RELEASE-01 keeps the historical
[`VALIDATION.md`](../../VALIDATION.md), [`RELEASE_NOTES_v0.1.1.1.md`](../../RELEASE_NOTES_v0.1.1.1.md),
[`RELEASE_MANIFEST.json`](../../RELEASE_MANIFEST.json), and [`SHA256SUMS.txt`](../../SHA256SUMS.txt)
in place, byte-for-byte. The root `CITATION.cff` and `.zenodo.json` become candidate
metadata, so their pre-candidate bytes from merge revision
`2115ea4e97bda8370e304ccc857895fa68decaa6` are copied here under the same filenames.
The historical `CITATION.cff` in this directory includes the repository URL update
made after the tag; the tag retains its original citation file.

The unchanged tag [`v0.1.1.1`](https://github.com/HenricTBoehm/PADC-Evidence-Lab/tree/v0.1.1.1)
(`3467a898a3399192e6117fbdcb434fb10671d90e`) is the complete historical source
snapshot, including its README, architecture, changelog, and checksummed files.
To verify the historical checksum list, export that tag into an empty directory
and run `sha256sum -c SHA256SUMS.txt` from its root. The root checksum list in the
development checkout is not an inventory of the candidate.
