#!/bin/sh
# Full-corpus reconstruction: one command from the original snapshot archive to checked payload hashes.
# Usage, from anywhere inside a checkout:  sh replay-kit/full-corpus.sh ARCHIVE_DIR [WORKERS]
#   ARCHIVE_DIR must contain ripe-apnic-original.tar.gz, ripe-apnic-original.tar.gz.sha256 and
#   dataset-manifest.sha256: the frozen RIPE NCC + APNIC snapshot of 2026-12-04 used in the earlier report
#   (see replay-kit/README.md for its origin and hashes).
# Steps: build the pinned signer and validator images; verify the archive and every file hash; re-sign the
# whole corpus under RSA-2048 and under pure ML-DSA-65 with fresh random keys; measure sizes; validate each
# tree with patched rpki-client and Routinator offline at the fixed clock 2026-12-04 03:00 UTC; compare with
# replay-kit/full-corpus-expected.json.
# Needs Docker (linux/amd64) with about 14 GB of memory and 15 GB free in its data root, network access for
# the image builds only, and about 1 to 1.5 hours on 8 cores. Work data stays in a Docker volume that is
# removed at the end (set KEEP=1 to keep it). Exit 0 and "FULL-CORPUS PASS" only if every check holds.
set -eu
export MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL='*'
[ $# -ge 1 ] || { echo "usage: sh replay-kit/full-corpus.sh ARCHIVE_DIR [WORKERS]" >&2; exit 2; }
SRC=$1
WORKERS=${2:-$(nproc 2>/dev/null || echo 4)}
for f in ripe-apnic-original.tar.gz ripe-apnic-original.tar.gz.sha256 dataset-manifest.sha256; do
  [ -f "$SRC/$f" ] || { echo "missing $SRC/$f" >&2; exit 2; }
done
cd "$(dirname "$0")/.."
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
OUT="replay-kit/results-full/$STAMP"
mkdir -p "$OUT"
VOL="mldsa-rpki-fullkit-$(echo "$STAMP" | tr 'TZ' 'tz')"
SAFE="--network none --cap-drop ALL --security-opt no-new-privileges"
W="--mount type=volume,source=$VOL,target=/w"
SIGNER=mldsa-rpki-kit-signer:1
VALID=mldsa-rpki-kit-validators:1
log() { echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $*" | tee -a "$OUT/progress.log"; }
cleanup() { [ "${KEEP:-0}" = 1 ] || docker volume rm "$VOL" > /dev/null 2>&1 || true; }
trap cleanup EXIT

log "[1/7] building the signer and validator images (pinned sources; the validator build takes several minutes)"
docker build --platform linux/amd64 -f replay-kit/signer.Dockerfile -t $SIGNER replay-kit > "$OUT/build-signer.log" 2>&1
docker build --platform linux/amd64 -f replay-kit/validators.Dockerfile -t $VALID . > "$OUT/build-validators.log" 2>&1

log "[2/7] loading the archive and the kit scripts into Docker volume $VOL"
docker volume create "$VOL" > /dev/null
(cd "$SRC" && tar -cf - ripe-apnic-original.tar.gz ripe-apnic-original.tar.gz.sha256 dataset-manifest.sha256) |
  docker run -i --rm $SAFE $W $SIGNER sh -c 'mkdir -p /w/src && tar --no-same-owner -xf - -C /w/src'
tar -cf - tools/full-corpus tools/validate/compare-payloads.py replay-kit/full-corpus-check.py replay-kit/full-corpus-expected.json |
  docker run -i --rm $SAFE $W $SIGNER sh -c 'mkdir -p /w/kit /w/rsa /w/mldsa65 && tar --no-same-owner -xf - -C /w/kit'

log "[3/7] verifying the archive SHA-256 and all 176,111 file hashes against the dataset manifest"
docker run --rm $SAFE $W $SIGNER sh -c 'python3 -B /w/kit/tools/full-corpus/verify-corpus.py /w/src/ripe-apnic-original.tar.gz /w/src/ripe-apnic-original.tar.gz.sha256 /w/src/dataset-manifest.sha256 /w/verify.json && python3 -B /w/kit/replay-kit/full-corpus-check.py /w /w/kit/replay-kit/full-corpus-expected.json verify' \
  > "$OUT/verify.log" 2>&1 || { log "archive verification FAILED (see $OUT/verify.log)"; exit 1; }

for m in rsa mldsa65; do
  log "[4/7] re-signing the corpus: $m, $WORKERS workers, keys in memory only"
  docker run --rm $SAFE $W -e PYTHONDONTWRITEBYTECODE=1 $SIGNER python3 -B /w/kit/tools/full-corpus/reissue-full.py \
    /w/src/ripe-apnic-original.tar.gz /w/src/dataset-manifest.sha256 /opt/signer/ripe-ncc-ta.cer /w/$m $m "$WORKERS" \
    2> "$OUT/reissue-$m.log"
done

log "[5/7] measuring repository sizes (method of the earlier report)"
docker run --rm $SAFE $W $SIGNER sh -c 'cd /w && python3 -B kit/tools/full-corpus/measure-sizes.py src/ripe-apnic-original.tar.gz original sizes-original.json && python3 -B kit/tools/full-corpus/measure-sizes.py rsa/tree.tar rsa sizes-rsa.json && python3 -B kit/tools/full-corpus/measure-sizes.py mldsa65/tree.tar mldsa65 sizes-mldsa65.json && chmod -R a+rwX /w' \
  > "$OUT/sizes.log" 2>&1

for m in rsa mldsa65; do
  for v in rpki-client routinator; do
    log "[6/7] validating $m with $v (no network, clock 2026-12-04 03:00 UTC)"
    docker run --rm $SAFE $W --tmpfs /work:rw,exec,size=12g,mode=1777 -e "MLDSA_FIXED_UTC=2026-12-04 03:00:00" \
      -e PYTHONDONTWRITEBYTECODE=1 $VALID python3 -B /w/kit/tools/full-corpus/validate-full.py $v /w/$m/tree.tar /w/$m/validate-$v \
      > "$OUT/validate-$m-$v.log" 2>&1 || log "validator run $m/$v exited non-zero (see $OUT/validate-$m-$v.log)"
  done
done

log "[7/7] checking archive, counts, canonical hashes and size ratios"
status=0
docker run --rm $SAFE $W $SIGNER python3 -B /w/kit/replay-kit/full-corpus-check.py /w /w/kit/replay-kit/full-corpus-expected.json \
  > "$OUT/report.json" || status=$?
docker run --rm $SAFE $W $SIGNER sh -c 'cd /w && tar -cf - verify.json sizes-*.json */summary.json */validate-*/metrics.json' | tar -xf - -C "$OUT"
(cd "$OUT" && sha256sum report.json verify.json sizes-*.json > SHA256SUMS)
if [ "$status" -eq 0 ]; then log "FULL-CORPUS PASS ($OUT/report.json)"; else log "FULL-CORPUS FAIL ($OUT/report.json)"; fi
exit "$status"
