#!/usr/bin/env bash
set -Eeuo pipefail
export LC_ALL=C TZ=UTC PQC_RPKI_BUILD_JOBS=8 CARGO_BUILD_JOBS=8
echo "START $(date -u +%FT%TZ)"
uname -a
dpkg-query -W
sha256sum experiments/composite-dependencies.json patches/{rpki-client-composite-experimental,rpki-rs-experimental-pqc,routinator-experimental-pqc}.patch
# Bundled JSON files are prior results, not evidence from this run.
mkdir /lab/new-evidence
cp results/composite-e2e/{rp-validation-matrix,routinator-matrix}.json /lab/new-evidence/
mv /lab/new-evidence/rp-validation-matrix.json /lab/new-evidence/upstream-rp-validation-matrix.json
mv /lab/new-evidence/routinator-matrix.json /lab/new-evidence/upstream-routinator-matrix.json
make composite-bootstrap
cp results/composite-e2e/rp-validation-matrix.json /lab/new-evidence/this-run-rp-validation-matrix.json
make routinator-experimental-bootstrap
make routinator-experimental-matrix
cp results/composite-e2e/routinator-matrix.json /lab/new-evidence/this-run-routinator-matrix.json
sha256sum /lab/new-evidence/this-run-*.json
echo "DONE $(date -u +%FT%TZ)"

