# Full corpus (Phase B)

All numbers below are taken from `RESULTS.json`, which `tools/full-corpus/summarize-full.py` builds from the local outputs. Large outputs (trees, native validator output, logs) are in `local/`, which git ignores. Their SHA-256 values are listed in `RESULTS.json` under `checksums`.

## Input
- Archive `snapshot-backup-2026-12-04/ripe-apnic-original.tar.gz`. Its SHA-256 matches the saved value, and all 176,111 files match `dataset-manifest.sha256` (287,037,145 bytes). That manifest is byte-identical to Paper 1 `repro/dataset-manifest.sha256`. See `corpus-verification.json`.
- Structure (`corpus-structure.json`): 33,010 CA certificates and 3 BGPsec router certificates; 33,011 CA key identifiers, counting the external RIPE NCC trust anchor template (Paper 1 `tal/ripe-ncc-ta.cer`); 1,502 manifests and 1,502 CRLs whose issuing certificate is not in the snapshot; 390 CAs whose repository is on a host outside the snapshot.

## Method
- `tools/full-corpus/reissue-full.py` applies the cohort v2 signer logic to every object. The whole snapshot forms one hierarchy under two lab trust anchors, with publication URIs unchanged. ML-DSA-65 uses OID 2.16.840.1.101.3.4.3.18 with parameters absent and SHA-512 as the CMS digest; RSA-2048 uses sha256WithRSAEncryption with a SHA-256 CMS digest. Manifest file hashes are SHA-256 in both trees. The 3,004 objects without an issuer in the snapshot are signed under placeholder study keys. No path leads to them from a trust anchor, so neither validator reaches them; they are kept so that both trees contain the same 176,111 files as Paper 1.
- `tools/full-corpus/validate-full.py` runs in container network mode none, with the clock fixed at 2026-12-04 03:00:00 UTC (the instant used by the Paper 1 reference run) and the work area on tmpfs. rpki-client reads a pre-populated cache (`-x -n`). Routinator (`PQC_RPKI_EXPERIMENTAL=1`, ASPA enabled) fetches through a loopback rsync daemon; rsync requests to any other host are refused and logged (`offline-refusals.log`).
- Baseline: Paper 1 reference output of rpki-client 9.9 on the unmodified snapshot, normalized with `tools/validate`.
- Runs: "a" checks correctness. Run "b" is the timing run, made one cell at a time with nothing else running. In run "a", the ML-DSA-65 cells overlapped with RSA signing, and the rpki-client log was written to a bind mount, so their timings are not used.

## Results
| Tree | Validator | Run | Exit | VRPs | ASPAs | vs baseline | Wall s | Peak RSS (process tree) MiB |
| --- | --- | --- | --- | ---: | ---: | --- | ---: | ---: |
| RSA-2048 | rpki-client | b | 0 | 505,889 | 3,092 | exact | 26.5 | 640 |
| RSA-2048 | Routinator | b | 0 | 505,889 | 3,092 | exact | 254.9 | 250 |
| ML-DSA-65 | rpki-client | b | 0 | 505,889 | 3,092 | exact | 59.8 | 1,125 |
| ML-DSA-65 | Routinator | b | 0 | 505,889 | 3,092 | exact | 305.2 | 432 |

All eight validation runs (2 trees x 2 validators x runs a and b) are exact against the baseline, with 0 missing and 0 extra VRPs or ASPAs. They are also exact across validators and across algorithms. Canonical SHA-256: VRPs `52a02ad6dd65b83e4893a611989acfd97cc075ff48576c635cea5d36129eca69`, ASPAs `e4d0ef3a3f2cfab34d7ba09d620de91290069b81d3f99f65eb8f7b8c22f9a0a0`.

Expected rejects: rpki-client reports 33,011 certificates, of which 390 are non-functional CAs, and 33,011 manifests, of which 390 fail to load. These are the same 390 as in the Paper 1 reference. They are the CAs whose publication point is hosted outside the snapshot, so their manifests do not exist. In run b, Routinator was refused 50 distinct rsync modules on external hosts, which together hold those 390 publication points. The 3,004 unreachable objects are not loaded by either validator.

## Size (Paper 1 method, RRDP snapshot.xml with gzip -6)
| Tree | Object bytes | x orig | snapshot.xml | gzip-6 | x orig (gzip) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original RSA | 287,037,145 | 1.000 | 406,479,986 | 176,059,743 | 1.000 |
| Re-signed RSA-2048 | 287,255,095 | 1.001 | 406,812,690 | 177,264,320 | 1.007 |
| ML-DSA-65 (official encoding) | 1,398,608,065 | 4.873 | 1,888,673,186 | 1,320,237,435 | 7.499 |
| Paper 1 ML-DSA-65 (liboqs OID) | 1,396,447,081 | 4.865 | 1,885,768,114 | 1,317,181,435 | 7.481 |

Per-type numbers are in `sizes-*.json`. The official encoding adds 2,160,984 bytes (0.15 %) over the Paper 1 liboqs-OID tree. The difference is consistent with the 64-byte SHA-512 message digest, compared with 32 bytes for SHA-256, in about 109,000 CMS objects.