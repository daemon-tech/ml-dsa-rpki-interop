# Replay kit test after the review fixes (2026-12-07 23:12 Europe/Berlin)

Fresh clone of commit 07bf76a (git status clean) into %TEMP%\mldsa-clone-test-07bf76a, then `sh replay-kit/replay.sh` from Git Bash with Docker Desktop. Output: REPLAY PASS, exit 0; report.json pass=true. Image layers came from the Docker build cache.

The proof gate for the same content is in ../../review-fixes-proof-gate (PROOF GATE PASS). The full-corpus command was tested separately from a fresh clone of 9f92a1f: ../../full-corpus/reconstruction/20261207T204952Z.
