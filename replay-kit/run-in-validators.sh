#!/bin/sh
# Runs inside the validators image with no network. Logs go to stderr, the JSON summary to stdout.
set -eu
cd /fixtures && sha256sum --quiet -c SHA256SUMS >&2
echo "synthetic fixture checksums OK" >&2
python3 -B /tools/validate-stage1.py >&2
python3 -B /kit/run-validators.py kit >&2
python3 -B /kit/summarize-validators.py
