#!/bin/sh
# AWS-LC verifier over the ASPA negative-test cases. /r = repository (ro), /o = output.
set -u
run() { # name source tal
  name=$1; shift; mkdir -p /o/$name
  python3 -B /r/tools/stage4/extract.py "$@" 2> /o/$name/extract.err | mldsa-awslc-verify /o/$name/failures.tsv > /o/$name/result.json
  echo "$name extract=$(test -s /o/$name/extract.err && echo stderr || echo ok) $(cut -c1-160 /o/$name/result.json)"
}
for f in synthetic cohort02; do for c in /r/evidence/negative-tests/$f-aspa/cases/*; do run neg-$f-$(basename $c) $c/repository $c/test.tal; done; done
echo STAGE4_ASPA_RUN_DONE
