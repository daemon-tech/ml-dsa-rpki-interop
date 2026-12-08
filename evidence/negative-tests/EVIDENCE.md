# Negative tests: evidence (Phase A, 2026-12-07)

Result: all 24 mutation cells (6 mutations x 2 validators x 2 fixtures) were rejected and the targeted payload was
absent. All 4 positive controls returned exactly the expected VRP and ASPA sets. No validator accepted a mutated object.
Machine-readable summary: RESULTS.json. Per-run detail: synthetic/runs/RESULTS-synthetic.json, cohort02/runs/RESULTS-cohort02.json.

## Validators and images
- rpki-client-portable 9.8 (patched, run with `-x`), binary sha256 ed3cddb55ed303312731b5869b33093c6797926f757513f2c13ba44db41761ef
- Routinator 0.15.2 (patched, `PQC_RPKI_EXPERIMENTAL=1`, `enable-aspa = true`), binary sha256 in RESULTS.json
- Validator image paper2-rpki-fixed-clock:20261206-r5 (sha256:8fb42390ea4fe9d2fdbcae2c8675a73d7effe137f4d70b5e0e7cc00fc119484a)
- Signing image pq-liboqs:0.16.0 (sha256:8923f048261d29b8b1008438d7ce3358d59ea268f918df0bab3124c5ef4e7569)
- All containers: `--network none --cap-drop ALL --security-opt no-new-privileges`, inputs mounted read-only, fresh validator caches.
- Clock (libfaketime on validator processes only): synthetic 2026-12-06 21:00:00 UTC, cohort case 02 2026-12-04 12:00:00 UTC.

## Method
A first, interrupted attempt (attempt0-unverified/) edited objects in place without re-hashing the manifest. Both validators
then stopped at the manifest hash check, so cases a-e never reached the signature, OID, parameter or eContent checks
(Routinator: "file has wrong manifest hash" for every case). That attempt is kept as a record and is not used.

This run re-seals each case first (reseal-mutate.py): every CA certificate, CRL, EE certificate, signed object and manifest
is re-signed with fresh ML-DSA-65 study keys; names, URIs, validity windows and ROA/ASPA eContent are copied unchanged from
the frozen input tree. The single mutation is applied before the issuing CA's manifest is built, so the manifest lists the
mutated file with its correct SHA-256 and is itself validly signed. Case f is the exception by design: the manifest is validly
signed but lists a wrong hash for the ROA. Each case has fresh keys and its own positive-control-equivalent: the untouched
ASPA in the same publication point must survive cases a, c, d and e.

Inputs: synthetic = fixtures/synthetic/ml-dsa-65 (1 TA, 1 ROA with 2 VRPs, 1 ASPA);
cohort case 02 = evidence/cohort/points/point-02/pq (TA + 3 CAs, ROA l3/0EB7317299AA11F1BAD0E41A7111F970.roa with 4 VRPs, 1 ASPA).
Expected sets: fixtures/synthetic/expected.json and evidence/cohort/points/point-02/source/pilot-expected.json.

Each mutation was self-checked in the signer with liboqs before validation (cases/<case>/mutation.json, check_after):
- a: SignerInfo.signature byte at index len/2 XOR 0x01; signature no longer verifies, digest still matches.
- b: Certificate.signatureValue byte at index len/2 XOR 0x01 on the CA whose publication point holds the ROA
  (synthetic: the TA certificate itself, whose self-signature is checked; cohort 02: non-TA CA l2/sfYJnZYvySdk5xe4l9ERPLfnbSk.cer).
- c: SignerInfo.signatureAlgorithm OID .3.18 -> .3.17 (ML-DSA-44), not re-signed; the ML-DSA-65 signature still verifies.
- d: SignerInfo.signatureAlgorithm parameters absent -> NULL, not re-signed; signature still verifies.
- e: last eContent byte XOR 0x01 after signing; signature over signedAttrs still verifies, message digest no longer matches.
- f: manifest fileList hash of the ROA, first byte XOR 0x01; manifest validly signed.

## Commands (PowerShell on the host; $r = this folder, $v1 = ..\pq-rpki-resign\pipeline)
```
docker run --rm --network none --cap-drop ALL --security-opt no-new-privileges -e PYTHONPATH=/v1 `
  --mount type=bind,source=$v1,target=/v1,readonly --mount type=bind,source=$r\tools\negative-tests\reseal-mutate.py,target=/reseal.py,readonly `
  --mount type=bind,source=<input tree>,target=/in,readonly --mount type=bind,source=$r\evidence\negative-tests\<fixture>,target=/dest `
  pq-liboqs:0.16.0 python3 -B /reseal.py /in /dest/cases
docker run --rm --network none --cap-drop ALL --security-opt no-new-privileges -e PYTHONPATH=/lab/src -e "PAPER2_FIXED_UTC=<clock>" `
  --mount type=bind,source=$r\tools\validate,target=/tools,readonly --mount type=bind,source=$r\tools\negative-tests\run-validators.py,target=/run.py,readonly `
  --mount type=bind,source=<expected.json>,target=/expected.json,readonly --mount type=bind,source=$r\evidence\negative-tests\<fixture>\cases,target=/cases,readonly `
  --mount type=bind,source=$r\evidence\negative-tests\<fixture>\runs,target=/out paper2-rpki-fixed-clock:20261206-r5 python3 -B /run.py <fixture>
```
Validator invocations inside the container: `rpki-client -x -n -d <cache> -t <case>/test.tal -j -vv <out>` and
`routinator --config <conf> -vv --repository-dir <cache> --no-rir-tals --extra-tals-dir <tals> --disable-rrdp --allow-dubious-hosts --log-repository-issues --rsync-command <wrapper> vrps --complete --format json --output <vrps.json>`.

## Results and log lines (identical verdicts on both fixtures; lines quoted from cohort case 02)
| Case | rpki-client | Routinator | Payload after |
| --- | --- | --- | --- |
| positive | exact | exact | 4 VRP + 1 ASPA (synthetic 2 + 1) |
| a ROA signature byte | `...0EB7...roa: CMS verification error` | `ROA ...0EB7...roa: signature verification failed.` | ROA gone, ASPA kept |
| b CA signature byte | `...l2/sfYJ...cer: certificate signature failure` | `CA certificagte ...l2/sfYJ...cer: signature verification failed.` (typo is Routinator's) | all below CA gone |
| c OID -> ML-DSA-44 | `...0EB7...roa: CMS verification error` | `ROA ...0EB7...roa: failed to decode.` | ROA gone, ASPA kept |
| d parameters NULL | `...0EB7...roa: ML-DSA-65 CMS signature parameters MUST be absent` | `ROA ...0EB7...roa: failed to decode.` | ROA gone, ASPA kept |
| e eContent byte | `...0EB7...roa: CMS verification error` | `ROA ...0EB7...roa: message digest mismatch in signed object.` | ROA gone, ASPA kept |
| f manifest hash | `...mft#40: bad message digest for 0EB7...roa` / `no valid manifest available` | `file has wrong manifest hash.` / `no valid manifest ... found.` | publication point gone (RFC 9286) |

Synthetic case b: rpki-client `ta/test/ca.cer: failed to verify signature`; Routinator `Trust anchor ...ca.cer: signature verification failed.`

## Notes and limits
- rpki-client's message for c (and a, e) is the generic "CMS verification error"; the log does not say whether it failed on the OID
  policy or on the ML-DSA-44 verification attempt. Routinator rejects c and d at decoding. Both outcomes are rejections.
- rpki-client also prints non-fatal "RFC 6487 section 4.5: ... commonName is not PrintableString" warnings for the synthetic
  fixture, including the passing positive control; subject/issuer names are copied unchanged from the upstream-generated fixture.
- Both validators use OpenSSL for ML-DSA verification; these tests do not show independence of the cryptographic backend.
- Two fixtures, one ROA target each. This is a targeted rejection check, not a fuzzing campaign.