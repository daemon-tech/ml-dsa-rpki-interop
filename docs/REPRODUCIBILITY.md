# Reproducibility

State on 7 December 2026. `docs/PROTOCOL.md` is the pre-results protocol.

## Gates

| Gate | Evidence | Status |
| --- | --- | --- |
| 0. Upstream baseline | `evidence/stage0/` (fresh build of the pinned lab, upstream fixture results, RSA control) | Done |
| 1. Synthetic fixture, RSA-2048 and ML-DSA-65, both validators, offline, fixed clock | `fixtures/synthetic/`, `evidence/stage0/release-replay-b/` (clean-checkout rebuild), replay kit | Done; exact |
| 2. Production-derived pilot and eight-case cohort | `evidence/pilot/`, `evidence/cohort/` (audit v3), `evidence/ripe-fix/` (case 01 amendment) | Done; exact in all eight cases, case 01 after the documented trust-anchor fix |
| 3a. Negative tests | `evidence/negative-tests/` (6 mutations x 2 fixtures x 2 validators; ASPA mutations g-k in `synthetic-aspa/` and `cohort02-aspa/`, AWS-LC verdicts in `evidence/stage4-aspa/`) | Done; all rejected, positive controls exact |
| 3b. Full corpus (176,111 objects, RSA-2048 and ML-DSA-65) | `evidence/full-corpus/` (`EVIDENCE.md`, `RESULTS.json`, size files, comparisons) | Done; 8 of 8 runs exact against the reference |
| 3c. Independent cryptographic check (AWS-LC, no OpenSSL) | `evidence/stage4/` (`EVIDENCE.md`, `STAGE4.json`) | Done; all verdicts as expected, 28 of 28 cells agree with the validators |
| 3d. Full-corpus timing series and reconstruction | `evidence/full-corpus/timing/` (10 rounds x 4 cells), `evidence/full-corpus/reconstruction/20261207T204952Z/` (`full-corpus.sh` from a fresh clone of 9f92a1f) | Done; 40 of 40 timed runs exact; reconstruction FULL-CORPUS PASS, 31 of 31 checks |
| 4. Release candidate | `replay-kit/` (one command, tested from a fresh clone: `evidence/replay-kit-test/`), `paper/review-2026-12-07/` | Public release v1.0.0 |

## How to repeat

| What | Command | Needs |
| --- | --- | --- |
| Synthetic results, negative tests and AWS-LC check, from source | `sh replay-kit/replay.sh` | Docker with network for the build; see `replay-kit/README.md` |
| Quick check of the working layout (synthetic replay, negative sample, audit v3, unit tests) | `powershell -File tools/drivers/proof-gate.ps1` | The study images `mldsa-rpki-fixed-clock:20261206-r5` and `pq-liboqs:0.16.0`, and the earlier report's pipeline folder next to this repository |
| Stage 4 over all sets | `powershell -File tools/drivers/run-stage4.ps1` | Image built from `tools/stage4/Dockerfile` (tag `mldsa-rpki-stage4-awslc:1`); the full-corpus set also needs the local ML-DSA tree |
| Full corpus | `tools/drivers/run-full-reissue.ps1`, `run-full-validation-queue.ps1`, then `tools/full-corpus/measure-sizes.py` and `summarize-full.py` | The frozen snapshot archive and several GB of free disk |
| Full corpus, one command from the original archive | `sh replay-kit/full-corpus.sh ARCHIVE_DIR` | The frozen snapshot archive and its dataset manifest; Docker with about 14 GB of memory and 15 GB free; see `replay-kit/README.md` |
| Full-corpus timing series (10 rounds x 4 cells) | `powershell -File tools/drivers/run-full-timing.ps1`, then `tools/full-corpus/summarize-timing.py` and `table5.py` | The local re-signed trees from the full-corpus run |
| ASPA negative tests (g to k) with AWS-LC check | `powershell -File tools/drivers/run-aspa-negative.ps1` | Images `pq-liboqs:0.16.0`, `mldsa-rpki-fixed-clock:20261206-r5`, `mldsa-rpki-stage4-awslc:1`; the earlier report's pipeline folder |

All validation runs use containers with `--network none`. Clocks: synthetic 2026-12-06 21:00 UTC, cohort 2026-12-04 12:00 UTC, full corpus 2026-12-04 03:00 UTC.

## What can and cannot be shared

- Shareable: code, Dockerfiles, synthetic fixture and its negative-test cases, expected records, all JSON results, comparison reports, canonical hashes, logs, and the checksums of the large local files.
- Not distributed: the frozen RIPE NCC/APNIC snapshot and the trees derived from it (cohort sources, full-corpus trees and caches, several GB). Their SHA-256 values are recorded in `evidence/full-corpus/RESULTS.json` and `evidence/full-corpus/corpus-verification.json`, so a holder of the snapshot can check them. Private keys were never written to disk.

## Known limits of the rebuild

- The base images are pinned by digest and the lab source by commit; OS packages are resolved at build time and are not frozen. The kit therefore compares payloads and verdicts, not binary hashes.
- `replay.sh` replays the synthetic fixture; `full-corpus.sh` reconstructs the full-corpus result from the snapshot archive. Cohort results are auditable against recorded evidence but not replayed.
- The local clean-clone runs are rehearsals by the author, not external replications.
- Both validators use OpenSSL. The AWS-LC check is independent at the level of signatures, digests and manifest hashes, not of full validation logic.

## Docker images

The list of study images and containers before cleanup, and what was removed, is in `docs/DOCKER-INVENTORY.md` and `docs/docker-cleanup.log`.
