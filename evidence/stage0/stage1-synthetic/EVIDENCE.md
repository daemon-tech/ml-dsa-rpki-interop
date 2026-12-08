# Synthetic PoC evidence (2026-12-06 UTC)

Stage 0: container paper2-rpki-stage0-20261206-r5 completed 20:37:57Z. The two matching VRPs came from fresh matrices; raw outputs, image ID, source pins, build and run logs are saved. Unmodified rpki-client was an RSA control only.

Stage 1: a synthetic RSA and a pure ML-DSA-65 repository each contained a CA, CRL, manifest, one ROA with two prefixes and one ASPA. Trust anchors are separate, with the same test resources. The expected records in tools/stage1-expected.json were set before execution: two VRPs for origin AS64496 and provider AS64497 authorized by customer AS64496. The ASPA is version 1 (draft-ietf-sidrops-aspa-profile-32 §3.1), not a claim about a finalized deployment profile.

Two fresh Docker containers paper2-rpki-stage1-fixed-b and -c ran with network mode none, read-only mounted fixtures and tools, and new validator caches. libfaketime 0.9.10-2.1 was applied only to validator subprocesses, not orchestration. Both used the same explicit UTC time 2026-12-06T21:00:00Z; Routinator reports that timestamp in native JSON. All four cells in each run matched the explicit expected records; canonical output SHA-256 values repeated across both runs. The first clock-wrapper attempt failed due to Python's sleep with the shim globally applied; its log is retained separately and is not one of the passing runs. Both validators use OpenSSL; the test measures cross-validator interoperability in these patched builds, not independence of the crypto implementation or production compatibility. It has not been independently repeated by an outside group.

Evidence: evidence-fixed-b/ and evidence-fixed-c/ (native JSON, normalized JSON, comparison reports, checksums, image and execution state). Evidence-a/ is exploratory, not fixed time. The public clean-checkout build and production-derived experiment have not been completed.

