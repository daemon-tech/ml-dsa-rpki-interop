# Replay kit

One command rebuilds the software and replays the headline checks of the paper on a small bundled input.

    sh replay-kit/replay.sh

Run it from a checkout of this repository on a linux/amd64 Docker host (on Windows, from Git Bash with Docker Desktop). The two image builds need network access to fetch pinned sources; every replay step runs with `--network none`, all capabilities dropped and no host directory mounted. A full run takes about 10 to 15 minutes, mostly for compiling the validators, and needs about 8 GB of free Docker disk space.

## What it does

1. Builds `mldsa-rpki-kit-validators:1` from `replay-kit/validators.Dockerfile`: patched rpki-client and Routinator from the pinned upstream lab (commit fb2c2f9) on a digest-pinned Ubuntu base, with the bundled inputs copied in.
2. Builds `mldsa-rpki-kit-verifier:1` from `tools/stage4/Dockerfile`: the AWS-LC ML-DSA-65 verifier (aws-lc-rs, versions fixed by `tools/stage4/Cargo.lock`).
3. In the validator container: checks the input hashes (`fixtures/synthetic/SHA256SUMS` and each case's `mutation.json`), validates the synthetic fixture with both validators under RSA-2048 and ML-DSA-65 at the fixed clock 2026-12-06 21:00 UTC, and runs both validators on the six negative-test cases and the positive control.
4. In the verifier container: checks every signature, CMS digest and manifest hash of the same inputs with AWS-LC, and compares all results with `replay-kit/expected.json`.

The script prints `REPLAY PASS` and exits 0 only if every value matches. Results go to `replay-kit/results/<UTC time>/`: `report.json` (all compared values and any mismatch), `validators.json`, build and run logs, and `SHA256SUMS`.

## Expected values

`replay-kit/expected.json` is generated from the recorded study evidence by `replay-kit/make-expected.py`:

| Check | Expected |
| --- | --- |
| Synthetic fixture, 4 cells (2 validators x 2 algorithms) | 2 VRPs, canonical SHA-256 `54a28b9d237315d455e0b643d5ab33a425d6a6067bceb88d5a1919e2b471b2f9`; 1 ASPA, canonical SHA-256 `fdcd75722219ea3778d489ee43fa1883d64bc7d9b1e4c865e4bede5fbc5c7dde` |
| Negative tests, 6 mutations x 2 validators | REJECTED (ROA payload absent) |
| Positive control x 2 validators | PASS_EXACT |
| AWS-LC, synthetic ML-DSA-65 fixture | 5 objects, no failed check |
| AWS-LC, each mutation | exactly one failed check on the mutated object |
| AWS-LC, synthetic RSA fixture | rejected (sanity check of the policy) |

Signatures are not regenerated: the kit replays signed inputs that are checked byte for byte. Package resolution inside the base images is not frozen, so the rebuilt binaries may differ in bytes from the study binaries; the kit compares payloads and verdicts, not binary hashes. The binary hashes of the rebuild are recorded in `report.json`.

## Scope

`replay.sh` covers the synthetic fixture. The full-corpus experiment has its own command, below. The cohort results depend on production-derived inputs that are not bundled; they can be audited against the recorded evidence and hashes in `evidence/`, but are not replayed.

## Full-corpus reconstruction

    sh replay-kit/full-corpus.sh ARCHIVE_DIR [WORKERS]

`ARCHIVE_DIR` holds the frozen RIPE NCC and APNIC snapshot of 4 December 2026 used in the earlier report: `ripe-apnic-original.tar.gz` (165,792,113 bytes, SHA-256 `5a939fddf681c9dbf4438e76a62699066cf11866e5688e6cf46ffc9b998ed7c6`), its `.sha256` file and `dataset-manifest.sha256` (SHA-256 `ba1ed621f5df21022c0f0762ab98163acee8223d409f71bf82ccd55e58e25865`). The archive is to be deposited with this work; its location will be added on release.

The command builds `mldsa-rpki-kit-signer:1` from `replay-kit/signer.Dockerfile` (liboqs 0.16.0 and the signer modules in `replay-kit/signer/`, vendored unchanged from pq-rpki-resign commit 6d6738a) and the validator image, verifies the archive and all 176,111 file hashes, re-signs the corpus under RSA-2048 and pure ML-DSA-65 with fresh random keys, measures the repository sizes, validates the four trees offline with both validators at 2026-12-04 03:00 UTC, and checks the result against `replay-kit/full-corpus-expected.json`:

| Check | Expected |
| --- | --- |
| Archive and dataset manifest | Hashes above; 176,111 files, 287,037,145 bytes |
| Objects written per tree | 176,112 (the snapshot plus the reissued RIPE NCC trust-anchor certificate) |
| Each of the 4 validator runs | 505,889 VRPs, canonical SHA-256 `52a02ad6dd65b83e4893a611989acfd97cc075ff48576c635cea5d36129eca69`; 3,092 ASPAs, canonical SHA-256 `e4d0ef3a3f2cfab34d7ba09d620de91290069b81d3f99f65eb8f7b8c22f9a0a0` |
| Size ratios to the original | Within 0.5% of the recorded ratios (ML-DSA-65: 4.8726 raw, 4.6464 snapshot XML, 7.4988 gzip) |

New keys change the object bytes on every run, so the reissued trees are not compared byte for byte; the payload sets are. It prints `FULL-CORPUS PASS` and exits 0 only if every check holds. Results go to `replay-kit/results-full/<UTC time>/`. It needs about 14 GB of memory for Docker, 15 GB of free Docker disk space and about 1 to 1.5 hours on 8 cores; work data stays in a Docker volume that is removed at the end. A run from a fresh clone of commit 9f92a1f took 77 minutes on an i7-9700K (8 cores) and passed all 31 checks; its results are in `evidence/full-corpus/reconstruction/20261207T204952Z/`.
