# Cross-validator interoperability of pure ML-DSA-65 in RPKI

Sam Moes ([ORCID 0009-0006-0674-5945](https://orcid.org/0009-0006-0674-5945)), December 2026. Version 1.0.0.

Source, evidence and replay kit for the paper *Cross-validator interoperability of pure ML-DSA-65 in RPKI: exact payload agreement from small fixtures to a full re-signed RIPE NCC/APNIC snapshot*. The paper is [`paper/review-2026-12-07/ml-dsa-rpki-interop.pdf`](paper/review-2026-12-07/ml-dsa-rpki-interop.pdf); its source is [`paper/ml-dsa-rpki-interop.md`](paper/ml-dsa-rpki-interop.md).

## Abstract

We tested whether two experimental RPKI validators produce the same validated route-origin payloads (VRPs) and Autonomous System Provider Authorization (ASPA) payloads when a repository is signed with RSA-2048 or with pure ML-DSA-65 in the encodings of RFC 9881 and RFC 9882. In an offline Docker testbed, patched rpki-client and Routinator exactly matched the expected payload sets for a synthetic fixture, a four-CA pilot and an eight-case cohort of production-derived publication points. We then re-signed all 176,111 objects of a frozen snapshot of the RIPE NCC and APNIC repositories, taken on 4 December 2026, as one hierarchy under each algorithm; this snapshot covers two of the five regional registries and is not the full global RPKI. Both validators returned 505,889 VRPs and 3,092 ASPA payloads in all eight full-corpus runs, identical by canonical SHA-256 to the reference output for the unmodified snapshot. The results establish agreement for specific reissued repositories and validator builds, not for unmodified validators or production deployment.

## Key results

| | rpki-client 9.8 (patched) | Routinator 0.15.2 (patched) |
| --- | --- | --- |
| Full corpus, RSA-2048 and ML-DSA-65 | 505,889 VRPs, 3,092 ASPAs, hashes equal to reference | same |
| Median validation time, 10 runs, RSA-2048 / ML-DSA-65 | 32.5 s / 70.0 s (2.15x) | 293.2 s / 344.9 s (1.18x) |
| Targeted malformations (11 variants, 5 on ASPA, 2 fixtures) | all rejected, only the affected records removed | all rejected, only the affected records removed |

- Repository size with ML-DSA-65: 4.87 times the raw object bytes and 7.50 times the gzip-compressed RRDP snapshot.
- An independent verifier built on AWS-LC (aws-lc-rs 1.19.0), without OpenSSL, reached the validators' verdict for every signature, digest and manifest hash it could check: 536,049 checks on the full corpus alone.
- The full-corpus result was reconstructed from a fresh clone with one command and passed all 31 checks.

## Reproduce

Requirements: Docker and a POSIX shell (Linux, macOS, or Git Bash on Windows). Builds fetch pinned sources, including the validator lab [marokiki/pqc-rpki-lab](https://github.com/marokiki/pqc-rpki-lab) at commit `fb2c2f9`, which is not bundled.

**Synthetic replay (minutes, no external data):**

    sh replay-kit/replay.sh

It builds both validators and the AWS-LC verifier, replays the signed synthetic repository and its negative tests offline, and prints `REPLAY PASS` only if every result matches `replay-kit/expected.json`.

**Full corpus (about 1.5 hours, needs the original snapshot archive):**

    sh replay-kit/full-corpus.sh ARCHIVE_DIR

`ARCHIVE_DIR` must contain `ripe-apnic-original.tar.gz` (SHA-256 `5a939fddf681c9dbf4438e76a62699066cf11866e5688e6cf46ffc9b998ed7c6`) and `dataset-manifest.sha256` (SHA-256 `ba1ed621f5df21022c0f0762ab98163acee8223d409f71bf82ccd55e58e25865`). The script checks both hashes, re-signs the corpus under both algorithms with keys held in memory only, validates it with both validators, and prints `FULL-CORPUS PASS` if all results match `replay-kit/full-corpus-expected.json`. Details in [`replay-kit/README.md`](replay-kit/README.md); everything that can and cannot be repeated is listed in [`docs/REPRODUCIBILITY.md`](docs/REPRODUCIBILITY.md).

## Repository layout

| Folder | Contents |
| --- | --- |
| `paper/` | Paper source, references, and `review-2026-12-07/` with the PDF, `Results.csv` (all table values with their evidence files) and checksums. |
| `replay-kit/` | One-command replays with expected values. |
| `docs/` | Protocol, pilot method, cohort amendment, reproducibility, Docker inventory. |
| `tools/` | Code by stage: `stage0`, `images`, `validate`, `sign`, `cohort`, `negative-tests`, `full-corpus`, `stage4` (AWS-LC verifier), `drivers`. See `tools/README.md`. |
| `fixtures/` | Frozen synthetic repositories with expected records and checksums. |
| `evidence/` | Recorded results of every stage. Large full-corpus outputs are not stored; their checksums are in `evidence/full-corpus/RESULTS.json`. |

Recorded logs were not edited except to replace local absolute paths, so their contents match the runs. Some still show the study's earlier working folder and Docker names. Private keys were never written to disk. File integrity: `sha256sum -c CHECKSUMS.sha256`.

## Data

The frozen RIPE NCC and APNIC snapshot of 4 December 2026 and the original snapshot objects used as cohort and pilot sources are not redistributed, in line with the RIPE NCC Certification Repository Terms and Conditions. The full-corpus experiment is rebuilt from the original archive with `replay-kit/full-corpus.sh` as described above. This repository is a filtered copy of the author's research repository at commit `7d11291`; superseded attempts and internal working files were left out (see the header of `CHECKSUMS.sha256`).

## How to cite

Sam Moes. *Cross-validator interoperability of pure ML-DSA-65 in RPKI.* December 2026. Zenodo, DOI: [10.5281/zenodo.24960459](https://doi.org/10.5281/zenodo.24960459). Code: https://github.com/daemon-tech/ml-dsa-rpki-interop, tag v1.0.0.

This work continues: Sam Moes, technical report, Zenodo, DOI [10.5281/zenodo.24843475](https://doi.org/10.5281/zenodo.24843475).

Machine-readable citation: [`CITATION.cff`](CITATION.cff).

## License

Code: MIT License, see [`LICENSE`](LICENSE). Paper (PDF and its Markdown source): Creative Commons Attribution 4.0 International (CC BY 4.0). Third-party code keeps its own license headers.
