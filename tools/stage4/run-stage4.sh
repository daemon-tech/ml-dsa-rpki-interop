#!/bin/sh
# Stage 4: run the AWS-LC verifier over every ML-DSA-65 object set. /r = repository (ro), /tree = full ML-DSA tree.tar (ro), /o = output.
set -u
run() { # name source tal...
  name=$1; shift; mkdir -p /o/$name
  python3 -B /r/tools/stage4/extract.py "$@" 2> /o/$name/extract.err | mldsa-awslc-verify /o/$name/failures.tsv > /o/$name/result.json
  echo "$name extract=$(test -s /o/$name/extract.err && echo stderr || echo ok) $(cat /o/$name/result.json | cut -c1-160)"
}
run synthetic /r/fixtures/synthetic/ml-dsa-65/repository /r/fixtures/synthetic/ml-dsa-65/test.tal
run sanity-rsa-synthetic /r/fixtures/synthetic/rsa/repository /r/fixtures/synthetic/rsa/test.tal
run cohort-01-ripe-fix /r/evidence/ripe-fix/pq/repository /r/evidence/ripe-fix/pq/test.tal
for i in 02 03 04 05 06 07 08; do run cohort-$i /r/evidence/cohort/points/point-$i/pq/repository /r/evidence/cohort/points/point-$i/pq/test.tal; done
for f in synthetic cohort02; do for c in /r/evidence/negative-tests/$f/cases/*; do run neg-$f-$(basename $c) $c/repository $c/test.tal; done; done
if [ -f /tree/tree.tar ]; then
  mkdir -p /tmp/t && tar -xf /tree/tree.tar -C /tmp/t tals
  run full-corpus /tree/tree.tar /tmp/t/tals/ripe.tal /tmp/t/tals/apnic.tal
fi
echo STAGE4_RUN_DONE