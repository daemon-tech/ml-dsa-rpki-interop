# Replay kit test after the rename (2026-12-07 16:07 Europe/Berlin)

Fresh clone of commit 1f7882a (git status clean) into %TEMP%\mldsa-clone-test, then `sh replay-kit/replay.sh` from Git Bash with Docker Desktop. Output: REPLAY PASS, exit 0; report.json pass=true. Image layers came from the Docker build cache; the upstream sources were not fetched again. The earlier no-cache builds are under ../attempt1-c4c927c.

The proof gate for the same commit is in ../../rename-proof-gate (synthetic 4/4, negative sample 8/8, audit v3 byte-identical, unit tests exit 0, PROOF GATE PASS).
