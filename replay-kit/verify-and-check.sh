#!/bin/sh
# Runs inside the verifier image with no network, in a folder holding the bundled inputs (sent as a tar on stdin).
set -eu
mkdir -p awslc
run() { n=$1; shift; mkdir -p awslc/$n
  python3 -B tools/stage4/extract.py "$@" 2> awslc/$n/extract.err | mldsa-awslc-verify awslc/$n/failures.tsv > awslc/$n/result.json; }
run synthetic fixtures/synthetic/ml-dsa-65/repository fixtures/synthetic/ml-dsa-65/test.tal
run sanity-rsa fixtures/synthetic/rsa/repository fixtures/synthetic/rsa/test.tal
for c in evidence/negative-tests/synthetic/cases/*; do run neg-$(basename $c) $c/repository $c/test.tal; done
python3 -B replay-kit/check.py
