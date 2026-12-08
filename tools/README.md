# tools/

| Folder | Purpose |
| --- | --- |
| `stage0/` | Build and check the two validators; collect and verify the first-stage evidence. |
| `images/` | Dockerfiles: fixed-clock image and offline runtime. |
| `validate/` | Adapters that turn each validator's output into one record format, the exact-set comparator, `validate-stage1.py` (synthetic replay) and `validate-pilot.py` (pilot and cohort). Unit tests are in `validate/tests/`. `stage1-expected.json` here is a placeholder: every runner mounts or copies the real expected-records file over it (`fixtures/synthetic/expected.json` for the synthetic replay). |
| `sign/` | Re-signing scripts. The `-v2` versions make the lab trust anchor self-issued and are the ones used for the final results. |
| `cohort/` | Cohort selection, structural check, RSA recheck for AS0 records and the evidence audit (v3 is current). |
| `negative-tests/` | `reseal-mutate.py` builds the malformed variants on a valid manifest; `run-validators.py` runs both validators on them. |
| `full-corpus/` | Full-snapshot pipeline: `verify-corpus.py` (input hashes), `probe-hierarchy.py` (structure), `reissue-full.py` (re-signing under RSA-2048 or ML-DSA-65), `validate-full.py` (offline validation with timing and memory), `measure-sizes.py` (raw, RRDP and gzip sizes), `summarize-full.py`. |
| `stage4/` | Independent verifier: Rust program on aws-lc-rs (`src/main.rs`, `Cargo.lock`, `Dockerfile`), the hash-free ASN.1 extractor `extract.py`, `run-stage4.sh` and `summarize-stage4.py`. |
| `drivers/` | PowerShell scripts that start the containers. They find the repository root from their own location. `proof-gate.ps1` is the quick check of the working folder; `make-checksums.ps1` regenerates `CHECKSUMS.sha256`. |


