# Stage 4: independent ML-DSA-65 verification with AWS-LC

Question: do the ML-DSA-65 signatures, CMS message digests and manifest hashes that both validators accepted (and the mutations they rejected) give the same verdicts when checked by a cryptographic library other than OpenSSL and liboqs?

## Method

- Verifier: `tools/stage4/src/main.rs`, built in `tools/stage4/Dockerfile` (image `paper2-stage4-awslc:1`). It uses aws-lc-rs 1.19.0 (aws-lc-sys 0.47.0, AWS-LC statically linked) for ML-DSA-65 verification and for SHA-256/SHA-512. The binary links only libc and libgcc_s (`environment.txt`); OpenSSL, liboqs and Python `cryptography` are not present in the decision path.
- Extractor: `tools/stage4/extract.py` parses objects with asn1crypto 1.5.1 (pure Python) and streams records (signed bytes, signature, issuer key, algorithm identifier) to the verifier. It computes no hash or signature: all `hashlib` functions are replaced by a function that raises, and the run asserts that `cryptography` and `oqs` were never imported. Signed bytes are taken from the original encodings, never re-serialized.
- Decisions made in Rust: the signature AlgorithmIdentifier must be exactly `30 0b 06 09 60 86 48 01 65 03 04 03 12` (id-ml-dsa-65, parameters absent, RFC 9881/9882), equal in the TBS and outer fields; the CMS digest algorithm must be SHA-512; the eContent SHA-512 must equal the signed message-digest attribute; the ML-DSA-65 signature over the DER signed attributes must verify under the EE key; each certificate and CRL signature must verify under the issuer key found by AKI to SKI (trust anchors by the TAL key); each manifest file hash (SHA-256) must match the file.
- Driver: `tools/drivers/run-stage4.ps1` -> `tools/stage4/run-stage4.sh` (network none, repository mounted read-only). Summary: `tools/stage4/summarize-stage4.py` -> `STAGE4.json`.

## Results (STAGE4.json)

| Set | Objects | Checks | Failed checks | Expected | As expected |
| --- | ---: | ---: | ---: | --- | --- |
| Synthetic ML-DSA-65 fixture | 5 | 14 | 0 | all pass | yes |
| Cohort 01 (RIPE, corrected anchor) to 08 (8 sets) | 11 to 2,726 per case | | 0 | all pass | 8 of 8 |
| Full corpus, ML-DSA-65 tree | 176,112 | 536,049 | 3,004 | only missing issuer keys of the 3,004 placeholder-issuer objects | yes |
| Sanity: synthetic RSA-2048 fixture | 5 | 14 | 11 | every object rejected by the ML-DSA-65 policy | yes |

Full corpus per check: certificate signatures 33,014 pass (33,013 certificates plus the RIPE TA template); CRL signatures 32,621 pass; EE certificate signatures 107,473 pass; CMS message digests 108,975 pass; CMS signatures 108,975 pass; manifest file hashes 141,987 pass; 0 failures among these. The 3,004 failures are 1,502 `crl:issuer-key` and 1,502 `ee-certificate:issuer-key` (manifests): the issuer certificate is not in the snapshot, so there is no key to check against. The failing object set equals the ledger set with status `reissued_unreachable_placeholder_issuer` exactly (`failed_objects_equal_placeholder_set: true`). These are the same objects neither validator can reach.

Negative tests (14 cases: 6 mutations plus positive control, on the synthetic fixture and cohort case 02): each mutation produced exactly one failed check on exactly the mutated object (`failures.tsv` per case):

| Case | AWS-LC failed check | Reason |
| --- | --- | --- |
| a ROA signature byte | ROA `cms:signature` | signature does not verify |
| b CA signature byte | CA `certificate:signature` | signature does not verify |
| c OID ML-DSA-44 | ROA `cms:signature` | algorithm is not ML-DSA-65 with absent parameters |
| d NULL parameters | ROA `cms:signature` | algorithm is not ML-DSA-65 with absent parameters |
| e eContent byte | ROA `cms:message-digest` | digest mismatch |
| f manifest hash | manifest `manifest:file-hash` | listed hash does not match the ROA |
| positive control | none | |

Agreement with the validators (evidence/negative-tests/RESULTS.json): 28 of 28 validator cells agree (2 fixtures x 7 cases x 2 validators; REJECTED for every mutation, PASS_EXACT versus all checks passing for the positive controls).

In case (b) the verifier checks every signature independently, so objects below the broken CA still verify; the validators reject them by chain. The verdict on the mutated object is what is compared.

## Notes

- Attempts 1 and 2 are kept in `evidence/full-corpus/local/` (git-ignored): attempt 1 re-serialized an already parsed TBS, which asn1crypto cannot do for an unknown key algorithm (cohort 07 and full corpus stopped early); attempt 2 had a definition-order error. Neither attempt produced a verdict that was used.
- Runtime of the full-corpus set: about 4 minutes (05:50 to 05:54 Europe/Berlin on 2026-12-07).