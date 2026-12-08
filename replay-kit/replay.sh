#!/bin/sh
# ML-DSA-65 RPKI interoperability replay kit: one command. Requires Docker (linux/amd64) and network access for the image builds only.
# Usage, from anywhere inside a checkout:  sh replay-kit/replay.sh
# Exit 0 and "REPLAY PASS" only if every output matches replay-kit/expected.json.
set -eu
cd "$(dirname "$0")/.."
OUT="replay-kit/results/$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$OUT"
SAFE="--network none --cap-drop ALL --security-opt no-new-privileges"
echo "[1/4] building validator image (pinned upstream source; takes several minutes)"
docker build --platform linux/amd64 -f replay-kit/validators.Dockerfile -t mldsa-rpki-kit-validators:1 . > "$OUT/build-validators.log" 2>&1
echo "[2/4] building AWS-LC verifier image"
docker build --platform linux/amd64 -t mldsa-rpki-kit-verifier:1 tools/stage4 > "$OUT/build-verifier.log" 2>&1
echo "[3/4] replaying the synthetic fixture and its negative tests on rpki-client and Routinator (offline)"
docker run --rm $SAFE mldsa-rpki-kit-validators:1 > "$OUT/validators.json" 2> "$OUT/validators.log"
echo "[4/4] independent AWS-LC check and comparison with expected.json (offline)"
status=0
tar -cf - fixtures/synthetic evidence/negative-tests/synthetic/cases tools/stage4/extract.py tools/stage4/manifest_asn1.py \
    replay-kit/verify-and-check.sh replay-kit/check.py replay-kit/expected.json -C "$OUT" validators.json |
  docker run -i --rm $SAFE mldsa-rpki-kit-verifier:1 sh -c 'mkdir -p /tmp/k && cd /tmp/k && tar --no-same-owner -xf - && sh replay-kit/verify-and-check.sh' \
  > "$OUT/report.json" || status=$?
(cd "$OUT" && sha256sum validators.json report.json > SHA256SUMS)
if [ "$status" -eq 0 ]; then echo "REPLAY PASS ($OUT/report.json)"; else echo "REPLAY FAIL ($OUT/report.json)"; fi
exit "$status"
