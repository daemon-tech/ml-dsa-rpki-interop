# RIPE-derived case 01: trust-anchor fix (Phase A, 2026-12-07)

## Before (kept unchanged in evidence/cohort/points/point-01/)
Patched rpki-client rejected the reissued lab trust anchor during the RSA control:
`rpki-client: ta/test/ca.cer: RFC 6487, 4.8.3: non-TA cert must not have matching AKI and SKI`
(evidence/cohort/points/point-01/rsa-rpki-client-rsa_stderr.log). Routinator returned the expected 1 VRP and 1 ASPA. No ML-DSA test was run.

## Root cause (fixture transformation, not the validator)
- The highest available source CA for this case is `ripe/ec334d0f3a18be0021b7b8e842287641acb1731a.cer`, issued by
  `ripe-ncc-ta` (subject != issuer). The RIPE TA certificate itself is not part of the selected closure.
- The v1 signers (tools/sign/pilot-reissue-rsa.py / tools/sign/pilot-reissue-mldsa.py) reissued that CA as the lab trust anchor: self-signed with a
  fresh key and AKI = SKI, but the issuer name was left as `CN=ripe-ncc-ta`. Decoded: subject CN ec334d0f..., issuer CN
  ripe-ncc-ta, self-issued False, AKI == SKI 8aabfd07....
- rpki-client (cert.c, upstream portable source in image paper2-rpki-stage0-built:20261206-r5) marks a certificate as TA only if
  OpenSSL sets EXFLAG_SS, which requires issuer == subject plus AKI absent or equal to SKI. Without EXFLAG_SI the certificate is
  classified as a CA, and RFC 6487 4.8.3 then forbids AKI == SKI. Routinator accepts the TAL key and does not apply this check.
- The seven APNIC cases start at `apnic-rpki-root-iana-origin`, which is already self-issued (decoded: self-issued True, no AKI),
  which is why they passed.

## Fix
tools/sign/pilot-reissue-rsa-v2.py and tools/sign/pilot-reissue-mldsa-v2.py differ from v1 by four lines: for the lab trust anchor (chain index 0) the
issuer name is set equal to the subject name before signing. This is a no-op for already self-issued source CAs. Validators,
inputs, clock, comparator (tools/validate) and expected set (evidence/cohort/points/point-01/source/pilot-expected.json) are unchanged.
New lab TA decoded: issuer == subject (CN ec334d0f...), AKI == SKI, both for RSA and ML-DSA-65.

## After (evidence/ripe-fix/, run by tools/drivers/run-case01-v2.ps1, 03:33 Europe/Berlin)
- RSA control: rsa_exit=0. rpki-client stderr has no errors; both validators returned exactly 1 VRP (AS200808 217.180.54.0/24-24)
  and 1 ASPA (AS200808 -> AS6939). Compare reports: rsa-compare-rpki-client-rsa.json, rsa-compare-routinator-rsa.json (status pass).
- ML-DSA-65: one signer run, two isolated replays: pq_exit=0, pq_exit=0. All four compare reports status pass.
- Canonical SHA-256 identical across RSA and both ML-DSA replays on both validators: VRPs bb5fd2d0c23313f53124bae43daa238d9882fb14478ea90a1fca5787bd33ac60,
  ASPAs 6316a4114792d6c011e6b4e5a09089ebe0dfb64fe3a81185a07133768ca6fc68.
- Docker: all three validation containers network=none, exit 0 (containers.txt).

## Scope
This changes the study's trust-anchor transformation after observing case 01's RSA result. It is recorded as a protocol
amendment (docs/COHORT-AMENDMENT.md, Amendment 2). No case was replaced or dropped. The live RIPE chain (ripe-ncc-ta) was not validated.