# Replay kit test from a clone of c4c927c (2026-12-07 Europe/Berlin)

1. 06:17 fresh clone of c4c927c into %TEMP%, both kit images rebuilt with docker build --no-cache (exit 0, exit 0), then sh replay-kit/replay.sh: REPLAY FAIL in step 3 (results 20261207T052435Z). Cause: the validator image copied tools/validate/stage1-expected.json, a placeholder holding the pilot expectation (3 VRPs), and did not overlay fixtures/synthetic/expected.json as the proof gate does. The validators themselves returned the expected 2 VRPs / 1 ASPA (canonical 54a28b9d... / fdcd7572...).
2. Fix 1, replay-kit/validators.Dockerfile: copy fixtures/synthetic/expected.json to /tools/stage1-expected.json. Rerun (20261207T053130Z): steps 1-3 pass, step 4 fails: tar in the verifier container runs as root without CAP_CHOWN and tries to restore the host owner.
3. Fix 2, replay-kit/replay.sh: tar --no-same-owner. Rerun (20261207T053619Z): REPLAY PASS, report.json pass=true, 0 problems.

The final test from a fresh clone of the fixed commit is in ../final/.
