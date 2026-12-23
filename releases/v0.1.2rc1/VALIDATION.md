# PADC Evidence Lab 0.1.2rc1 — Candidate validation

This report qualifies an unpublished candidate under serial, single-writer use.
It does not replace the [historical v0.1.1.1 validation record](../../VALIDATION.md).
The [EL-RELEASE-01 results](../../docs/EL_RELEASE_01_RESULTS.md) identify the exact
source and package receipts.

## Evidence trail

| Layer | Result and scope |
|---|---|
| Historical v0.1.1.1 report | 24/24 with Python 3.13.5, Pydantic 2.13.4 and pytest 9.0.2. The independently **reported** MCP/build recheck cited there was for **v0.1.1**, not that v0.1.1.1 artifact. |
| [EL-TEST-01](../../docs/EL_TEST_01_RESULTS.md) | Clean 24/24 baseline; 46/46 after offline adversarial expansion, in the checkout and against an installed wheel. Live stdio confirmed the five-tool capability boundary and the exploratory probes identified memory/disk divergence. |
| [EL-PERSIST-01](../../docs/EL_PERSIST_01_RESULTS.md) | Clean 46/46 merged baseline; 54/54 with eight characterization scenarios. The live store could rely on unpersisted mutations, and an exception did not establish whether the primary snapshot had already been replaced. |
| [EL-PERSIST-02 and R01](../../docs/EL_PERSIST_02_RESULTS.md#independent-review-correction--el-persist-02-r01-pr-14) | 62/62 for the original hardening. Independent review reproduced an unknown review ID returning `False` on an invalidated store. The regression failed before changing the registry lookup to guarded `get_review()`, then passed with the full 63-test suite. Healthy stores still return `False`; invalidated stores raise `EvidenceStoreUnavailableError` chained to the original failure. |
| Independently inspected GitHub CI | [PR #14 run 51338248223](https://github.com/HenricTBoehm/PADC-Evidence-Lab/actions/runs/51338248223) identified corrected head `0662b3fed84bedec5965b16d4bc731b3338c8545`. All four Python jobs (3.10, 3.11, 3.12 and 3.13) passed; each job log showed 63 passed and each package-build step succeeded. This is unconstrained PR CI, not a run of the candidate. |
| Newly executed clean baseline | PR #14 merged as `2115ea4e97bda8370e304ccc857895fa68decaa6`. Local `compileall` passed and 63/63 tests passed before candidate changes. |
| Newly executed candidate qualification | Compile clean, 63/63 from the exact source export and 63/63 using the installed wheel and the sdist's tests outside the checkout. Isolated sdist/wheel build, fresh installation/import, matching live MCP descriptors, and normal and failure paths passed. Exact input and output hashes and command output are in the local qualification bundle. |

## Candidate checks and environment

Debian 13.7 x86-64, Python 3.13.5, MCP and mcp-types 2.3.0, Pydantic 2.14.1
and pydantic-core 2.50.1, pytest 9.2.0, AnyIO 4.16.0, build 1.6.1 and
Hatchling 1.33.0. The installed-wheel run uses the matching constrained
dependencies from a local wheelhouse. See the [qualification record](../../docs/EL_RELEASE_01_RESULTS.md)
for the installer versions and captured commands.

- Compile `src` and `tests`, then run `python -m pytest -ra` from the exact source
  export in a dedicated environment. Use an isolated `python -m build` with
  `PIP_NO_INDEX=1` and `PIP_FIND_LINKS` set to the recorded local wheelhouse.
- In a clean venv, install the built wheel with its development dependencies
  without an index. Check `__version__`, distribution version and import paths
  using `python -I`. Run `python -I -m pytest -ra -o pythonpath= <unpacked-sdist>/tests`
  from a separate neutral directory so that the package is imported from `site-packages`.
- Compare live `tools/list` descriptors (full schemas) to those of the merged
  baseline. The suite exercises normal tool behavior and a real stdio write
  failure, checks that the failed instance stays unavailable without a receipt,
  and confirms recovery by reopening the primary state with a new server. All
  fixtures and the state files are temporary and synthetic.

No candidate matrix beyond the local Python 3.13.5 run was executed. No live model
call, crash or power-loss test, concurrent writer test, or semantic adjudication
was performed. Binary distribution and repository checksums identify bytes; they
do not establish cryptographic integrity of live EvidenceStore state.
