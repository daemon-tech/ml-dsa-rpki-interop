# Docker inventory and cleanup (former paper2-* names)

Note (2026-12-07, later): this file records the state and removals under the former names and is kept as written. Afterwards the kept images were retagged to the new names (same image IDs): paper2-rpki-fixed-clock, paper2-rpki-offline, paper2-rpki-stage0 became mldsa-rpki-fixed-clock, mldsa-rpki-offline, mldsa-rpki-stage0 (tag 20261206-r5); paper2-stage4-awslc:1 became mldsa-rpki-stage4-awslc:1; the kit images became mldsa-rpki-kit-validators:1 and mldsa-rpki-kit-verifier:1. The old tags were removed after the checks with the new names passed.

Recorded 2026-12-07 06:07 Europe/Berlin, before any removal. Scope: containers and images whose name starts with paper2. Nothing else was touched; the volume pqdata and the other named volumes were not touched.

Rule applied: remove exited paper2-* containers and paper2-* images that the final replay kit does not use and that can be rebuilt from Dockerfiles in this repository. Exceptions recorded below.

## Images

| Image | ID | Size | Created | Action |
| --- | --- | --- | --- | --- |
| paper2-stage4-awslc:1 | 5f2660870a87 | 182MB | 2026-12-07 05:47:25 +0100 CET | keep: AWS-LC verifier used by tools/drivers/run-stage4.ps1 |
| paper2-rpki-repro:candidate-b | 2e62ec55ec74 | 5.7GB | 2026-12-06 22:40:09 +0100 CET | remove: superseded build stage or rehearsal image; rebuildable (tools/stage0/Dockerfile, replay-kit/validators.Dockerfile) |
| paper2-rpki-fixed-clock:20261206-r5 | 8fb42390ea4f | 974MB | 2026-12-06 21:51:03 +0100 CET | keep: validator runtime of the study; used by tools/drivers/proof-gate.ps1 and the recorded runs |
| paper2-rpki-stage0-built:20261206-r5 | 0f358fc16a5b | 5.57GB | 2026-12-06 21:49:34 +0100 CET | remove: superseded build stage or rehearsal image; rebuildable (tools/stage0/Dockerfile, replay-kit/validators.Dockerfile) |
| paper2-rpki-offline:20261206-r5 | 47a517f34940 | 972MB | 2026-12-06 21:49:23 +0100 CET | keep: parent of the fixed-clock image (untagging frees no space) |
| paper2-rpki-stage0:20261206-r5 | 340c6f3e1bfa | 810MB | 2026-12-06 21:32:09 +0100 CET | keep: parent of the offline image (untagging frees no space) |
| paper2-rpki-stage0:20261206-r4 | d97f89c7052a | 809MB | 2026-12-06 21:21:27 +0100 CET | remove: superseded build stage or rehearsal image; rebuildable (tools/stage0/Dockerfile, replay-kit/validators.Dockerfile) |
| paper2-rpki-stage0:20261206-r3 | 41c2fcbf5948 | 808MB | 2026-12-06 21:17:25 +0100 CET | remove: superseded build stage or rehearsal image; rebuildable (tools/stage0/Dockerfile, replay-kit/validators.Dockerfile) |
| paper2-rpki-stage0:20261206-r2 | 7bfe1b94d7d7 | 808MB | 2026-12-06 21:17:17 +0100 CET | remove: superseded build stage or rehearsal image; rebuildable (tools/stage0/Dockerfile, replay-kit/validators.Dockerfile) |
| paper2-rpki-stage0:20261206 | f8c3f5e3b971 | 808MB | 2026-12-06 21:16:30 +0100 CET | remove: superseded build stage or rehearsal image; rebuildable (tools/stage0/Dockerfile, replay-kit/validators.Dockerfile) |

The replay kit builds its own images, paper2-kit-validators:1 and paper2-kit-verifier:1; they are kept.

## Containers

112 paper2-* containers, all exited. Containers that mount a named Docker volume are left in place, so that no volume (in particular pqdata) is touched in any way; all others are removed with docker rm (no volume removal).

| Container | Image | Status | Created | Named volume | Action |
| --- | --- | --- | --- | --- | --- |
| paper2-full-reissue-mldsa65-20261207041840 | pq-liboqs:0.16.0 | Exited (0) 2 hours ago | 2026-12-07 04:18:40 +0100 CET |  | removed |
| paper2-full-corpus-rsa-validate-b | 8fb42390ea4f | Exited (137) 4 hours ago | 2026-12-07 00:23:08 +0100 CET | pqr-v1-20261204-run | left in place (mounts a named volume) |
| paper2-full-corpus-rsa-coverage-b | 8923f048261d | Exited (0) 6 hours ago | 2026-12-07 00:23:04 +0100 CET |  | removed |
| paper2-full-corpus-rsa-build-b | 8923f048261d | Exited (0) 6 hours ago | 2026-12-06 23:18:46 +0100 CET | pqr-v1-20261204-run | left in place (mounts a named volume) |
| paper2-full-amendment-smoke-a-reaudit | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 23:18:37 +0100 CET |  | removed |
| paper2-full-amendment-smoke-a | pq-liboqs:0.16.0 | Exited (1) 7 hours ago | 2026-12-06 23:18:24 +0100 CET |  | removed |
| paper2-full-corpus-publication-plan-b | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 23:18:01 +0100 CET |  | removed |
| paper2-full-corpus-parent-impact-a | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 23:17:37 +0100 CET | pqr-v1-20261204-run | left in place (mounts a named volume) |
| paper2-full-corpus-rsa-build-a | 8923f048261d | Exited (137) 7 hours ago | 2026-12-06 23:17:11 +0100 CET | pqr-v1-20261204-run | left in place (mounts a named volume) |
| paper2-full-keygen-preflight-b | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 23:16:56 +0100 CET |  | removed |
| paper2-full-corpus-publication-plan-a | 8923f048261d | Exited (0) 7 hours ago | 2026-12-06 23:16:25 +0100 CET | pqr-v1-20261204-run | left in place (mounts a named volume) |
| paper2-full-reissue-portability-matrix-c | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 23:15:55 +0100 CET |  | removed |
| paper2-full-reissue-portability-matrix-b | paper2-rpki-fixed-clock:20261206-r5 | Exited (1) 7 hours ago | 2026-12-06 23:15:20 +0100 CET |  | removed |
| paper2-full-reissue-portability-matrix-a | paper2-rpki-fixed-clock:20261206-r5 | Exited (1) 7 hours ago | 2026-12-06 23:15:12 +0100 CET |  | removed |
| paper2-full-reissue-portability-a | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 23:15:03 +0100 CET |  | removed |
| paper2-full-signing-preflight-a | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 23:14:38 +0100 CET |  | removed |
| paper2-ml-dsa-conformance-replay-c-null-parameters | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 23:14:24 +0100 CET |  | removed |
| paper2-ml-dsa-conformance-replay-c-unsupported-oid | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 23:14:21 +0100 CET |  | removed |
| paper2-ml-dsa-conformance-replay-c-bad-signature | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 23:14:17 +0100 CET |  | removed |
| paper2-ml-dsa-conformance-replay-c-valid | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 23:14:14 +0100 CET |  | removed |
| paper2-ml-dsa-conformance-build-replay-c | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 23:14:11 +0100 CET |  | removed |
| paper2-full-validator-portability-a-check | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 23:13:34 +0100 CET |  | removed |
| paper2-full-validator-portability-a | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 23:13:16 +0100 CET |  | removed |
| paper2-ripe-anchor-audit-packaged | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 23:13:00 +0100 CET |  | removed |
| paper2-ripe-pq-b-verify-packaged | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 23:12:56 +0100 CET |  | removed |
| paper2-ripe-pq-a-verify-packaged | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 23:12:52 +0100 CET |  | removed |
| paper2-ripe-pq-build-packaged | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 23:12:50 +0100 CET |  | removed |
| paper2-ripe-rsa-verify-packaged | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 23:12:46 +0100 CET |  | removed |
| paper2-ripe-rsa-build-packaged | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 23:12:43 +0100 CET |  | removed |
| paper2-rrdp-synthetic | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 23:12:37 +0100 CET |  | removed |
| paper2-ml-dsa-conformance-b-null-parameters | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 23:12:36 +0100 CET |  | removed |
| paper2-ml-dsa-conformance-b-unsupported-oid | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 23:12:33 +0100 CET |  | removed |
| paper2-ml-dsa-conformance-b-bad-signature | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 23:12:29 +0100 CET |  | removed |
| paper2-ml-dsa-conformance-b-valid | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 23:12:25 +0100 CET |  | removed |
| paper2-ml-dsa-conformance-build-b | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 23:12:22 +0100 CET |  | removed |
| paper2-ml-dsa-conformance-build-a | pq-liboqs:0.16.0 | Exited (1) 7 hours ago | 2026-12-06 23:12:11 +0100 CET |  | removed |
| paper2-ripe-anchor-audit-v2b | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 23:12:04 +0100 CET |  | removed |
| paper2-rrdp-historical-reference | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 23:12:03 +0100 CET | pqdata | left in place (mounts a named volume) |
| paper2-full-corpus-inventory-a | 8923f048261d | Exited (0) 7 hours ago | 2026-12-06 23:11:57 +0100 CET | pqr-v1-20261204-run | left in place (mounts a named volume) |
| paper2-ripe-anchor-audit-v2 | pq-liboqs:0.16.0 | Exited (1) 7 hours ago | 2026-12-06 23:11:57 +0100 CET |  | removed |
| paper2-ripe-pq-check-v2-b | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 23:11:34 +0100 CET |  | removed |
| paper2-ripe-pq-check-v2-a | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 23:11:32 +0100 CET |  | removed |
| paper2-ripe-pq-gen-v2 | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 23:11:28 +0100 CET |  | removed |
| paper2-ripe-rsa-check-v2 | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 23:11:17 +0100 CET |  | removed |
| paper2-ripe-rsa-gen-v2 | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 23:11:10 +0100 CET |  | removed |
| paper2-cohort-pq-check-point-08-v2-b | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 22:54:47 +0100 CET |  | removed |
| paper2-cohort-pq-check-point-08-v2-a | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 22:54:43 +0100 CET |  | removed |
| paper2-cohort-pq-build-point-08-v2 | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 22:54:42 +0100 CET |  | removed |
| paper2-cohort-pq-check-point-07-v2-b | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 22:53:59 +0100 CET |  | removed |
| paper2-cohort-pq-check-point-07-v2-a | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 22:53:17 +0100 CET |  | removed |
| paper2-cohort-pq-build-point-07-v2 | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 22:51:40 +0100 CET |  | removed |
| paper2-rpki-cohort-as0-rsa-recheck | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 22:51:31 +0100 CET |  | removed |
| paper2-cohort-rsa-check-point-08-v1 | paper2-rpki-fixed-clock:20261206-r5 | Exited (1) 7 hours ago | 2026-12-06 22:50:55 +0100 CET |  | removed |
| paper2-cohort-pq-check-point-06-v1-b | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 22:50:55 +0100 CET |  | removed |
| paper2-cohort-rsa-build-point-08-v1 | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 22:50:52 +0100 CET |  | removed |
| paper2-cohort-pq-check-point-06-v1-a | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 22:50:52 +0100 CET |  | removed |
| paper2-cohort-pq-build-point-06-v1 | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 22:50:49 +0100 CET |  | removed |
| paper2-cohort-pq-check-point-05-v1-b | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 22:50:46 +0100 CET |  | removed |
| paper2-cohort-pq-check-point-05-v1-a | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 22:50:43 +0100 CET |  | removed |
| paper2-cohort-pq-build-point-05-v1 | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 22:50:42 +0100 CET |  | removed |
| paper2-cohort-pq-check-point-04-v1-b | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 22:50:38 +0100 CET |  | removed |
| paper2-cohort-pq-check-point-04-v1-a | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 22:50:36 +0100 CET |  | removed |
| paper2-cohort-pq-build-point-04-v1 | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 22:50:34 +0100 CET |  | removed |
| paper2-cohort-pq-check-point-03-v1-b | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 22:50:31 +0100 CET |  | removed |
| paper2-cohort-pq-check-point-03-v1-a | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 22:50:28 +0100 CET |  | removed |
| paper2-cohort-pq-build-point-03-v1 | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 22:50:26 +0100 CET |  | removed |
| paper2-cohort-pq-check-point-02-v1-b | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 22:50:23 +0100 CET |  | removed |
| paper2-cohort-pq-check-point-02-v1-a | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 22:50:20 +0100 CET |  | removed |
| paper2-cohort-pq-build-point-02-v1 | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 22:50:18 +0100 CET |  | removed |
| paper2-cohort-rsa-check-point-07-v1 | paper2-rpki-fixed-clock:20261206-r5 | Exited (1) 7 hours ago | 2026-12-06 22:50:03 +0100 CET |  | removed |
| paper2-cohort-rsa-build-point-07-v1 | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 22:46:25 +0100 CET |  | removed |
| paper2-cohort-freeze-point-08-v1 | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 22:46:24 +0100 CET |  | removed |
| paper2-cohort-rsa-check-point-06-v1 | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 22:45:48 +0100 CET |  | removed |
| paper2-cohort-rsa-build-point-06-v1 | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 22:45:46 +0100 CET |  | removed |
| paper2-cohort-freeze-point-07-v1 | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 22:45:45 +0100 CET |  | removed |
| paper2-cohort-rsa-check-point-05-v1 | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 22:45:36 +0100 CET |  | removed |
| paper2-cohort-rsa-build-point-05-v1 | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 22:45:34 +0100 CET |  | removed |
| paper2-cohort-freeze-point-06-v1 | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 22:45:32 +0100 CET |  | removed |
| paper2-cohort-rsa-check-point-04-v1 | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 22:45:21 +0100 CET |  | removed |
| paper2-cohort-rsa-build-point-04-v1 | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 22:45:19 +0100 CET |  | removed |
| paper2-cohort-freeze-point-05-v1 | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 22:45:19 +0100 CET |  | removed |
| paper2-cohort-rsa-check-point-03-v1 | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 22:45:08 +0100 CET |  | removed |
| paper2-cohort-rsa-build-point-03-v1 | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 22:45:06 +0100 CET |  | removed |
| paper2-cohort-freeze-point-04-v1 | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 22:45:05 +0100 CET |  | removed |
| paper2-cohort-rsa-check-point-02-v1 | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 7 hours ago | 2026-12-06 22:45:03 +0100 CET |  | removed |
| paper2-cohort-rsa-build-point-02-v1 | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 22:45:01 +0100 CET |  | removed |
| paper2-cohort-rsa-check-point-01-v1 | paper2-rpki-fixed-clock:20261206-r5 | Exited (1) 7 hours ago | 2026-12-06 22:44:57 +0100 CET |  | removed |
| paper2-cohort-rsa-build-point-01-v1 | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 22:44:55 +0100 CET |  | removed |
| paper2-cohort-freeze-point-03-v1 | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 22:44:49 +0100 CET |  | removed |
| paper2-cohort-freeze-point-02-v1 | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 22:44:37 +0100 CET |  | removed |
| paper2-cohort-freeze-point-01-v1 | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 22:44:23 +0100 CET |  | removed |
| paper2-rpki-release-replay-b | paper2-rpki-repro:candidate-b | Exited (0) 7 hours ago | 2026-12-06 22:42:37 +0100 CET |  | removed |
| paper2-rpki-cohort-closure-v2b | pq-liboqs:0.16.0 | Exited (0) 7 hours ago | 2026-12-06 22:37:33 +0100 CET |  | removed |
| paper2-rpki-cohort-closure-v2 | paper2-rpki-fixed-clock:20261206-r5 | Exited (1) 7 hours ago | 2026-12-06 22:37:02 +0100 CET |  | removed |
| paper2-rpki-pilot-matrix-b | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 8 hours ago | 2026-12-06 22:16:21 +0100 CET |  | removed |
| paper2-rpki-pilot-matrix-a | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 8 hours ago | 2026-12-06 22:16:18 +0100 CET |  | removed |
| paper2-rpki-pilot-pq-gen-a | pq-liboqs:0.16.0 | Exited (0) 8 hours ago | 2026-12-06 22:16:10 +0100 CET |  | removed |
| paper2-rpki-pilot-rsa-a | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 8 hours ago | 2026-12-06 22:15:45 +0100 CET |  | removed |
| paper2-rpki-pilot-rsa-gen-a | pq-liboqs:0.16.0 | Exited (0) 8 hours ago | 2026-12-06 22:15:36 +0100 CET |  | removed |
| paper2-rpki-pilot-freeze-a | pq-liboqs:0.16.0 | Exited (0) 8 hours ago | 2026-12-06 22:14:52 +0100 CET |  | removed |
| paper2-rpki-pilot-closure-a | pq-liboqs:0.16.0 | Exited (0) 8 hours ago | 2026-12-06 22:13:31 +0100 CET |  | removed |
| paper2-rpki-stage1-fixed-c | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 8 hours ago | 2026-12-06 21:51:46 +0100 CET |  | removed |
| paper2-rpki-stage1-fixed-b | paper2-rpki-fixed-clock:20261206-r5 | Exited (0) 8 hours ago | 2026-12-06 21:51:27 +0100 CET |  | removed |
| paper2-rpki-stage1-fixed-a | paper2-rpki-fixed-clock:20261206-r5 | Exited (1) 8 hours ago | 2026-12-06 21:51:05 +0100 CET |  | removed |
| paper2-rpki-stage1-exploratory-b | paper2-rpki-offline:20261206-r5 | Exited (0) 8 hours ago | 2026-12-06 21:50:42 +0100 CET |  | removed |
| paper2-rpki-stage1-exploratory-a | paper2-rpki-offline:20261206-r5 | Exited (0) 8 hours ago | 2026-12-06 21:50:29 +0100 CET |  | removed |
| paper2-rpki-stage1-gen-a | paper2-rpki-offline:20261206-r5 | Exited (0) 8 hours ago | 2026-12-06 21:50:13 +0100 CET |  | removed |
| paper2-rpki-stage0-20261206-r5 | paper2-rpki-stage0:20261206-r5 | Exited (0) 8 hours ago | 2026-12-06 21:32:38 +0100 CET |  | removed |
| paper2-rpki-stage0-20261206-r4 | paper2-rpki-stage0:20261206-r4 | Exited (2) 9 hours ago | 2026-12-06 21:21:29 +0100 CET |  | removed |
| paper2-rpki-stage0-20261206-r3 | paper2-rpki-stage0:20261206-r3 | Exited (2) 9 hours ago | 2026-12-06 21:17:27 +0100 CET |  | removed |
| paper2-rpki-stage0-20261206-r2 | paper2-rpki-stage0:20261206-r2 | Exited (2) 9 hours ago | 2026-12-06 21:17:19 +0100 CET |  | removed |
| paper2-rpki-stage0-20261206 | paper2-rpki-stage0:20261206 | Exited (2) 9 hours ago | 2026-12-06 21:17:01 +0100 CET |  | removed |

## State after the final pass (2026-12-07, Europe/Berlin)

The clean-clone test rebuilt both kit images with `docker build --no-cache`; the previous kit image IDs (validators 09a8cc5b8c41, verifier c373675fda2c) no longer exist. No other image or container was removed in this pass.

| Image | ID | Size |
| --- | --- | --- |
| paper2-kit-validators:1 | 100daa0e63c1 | 5.7GB |
| paper2-kit-verifier:1 | c4f0971fbcbd | 182MB |
| paper2-stage4-awslc:1 | 5f2660870a87 | 182MB |
| paper2-rpki-fixed-clock:20261206-r5 | 8fb42390ea4f | 974MB |
| paper2-rpki-offline:20261206-r5 | 47a517f34940 | 972MB |
| paper2-rpki-stage0:20261206-r5 | 340c6f3e1bfa | 810MB |

Exited paper2 containers left in place because they mount named volumes (pqdata or pqr-v1-20261204-run), which this study does not touch:

| Container | Status |
| --- | --- |
| paper2-full-corpus-rsa-validate-b | Exited (137) 5 hours ago |
| paper2-full-corpus-rsa-build-b | Exited (0) 6 hours ago |
| paper2-full-corpus-parent-impact-a | Exited (0) 7 hours ago |
| paper2-full-corpus-rsa-build-a | Exited (137) 7 hours ago |
| paper2-full-corpus-publication-plan-a | Exited (0) 7 hours ago |
| paper2-rrdp-historical-reference | Exited (0) 7 hours ago |
| paper2-full-corpus-inventory-a | Exited (0) 7 hours ago |
