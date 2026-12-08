#!/bin/sh
# Build the paper PDF with pandoc and XeLaTeX (image pandoc/latex:3.6). Usage: build-pdf.sh INPUT.md OUTPUT.pdf
set -eu
pandoc "$1" --from markdown --shift-heading-level-by=-1 --pdf-engine=xelatex \
  -V geometry:margin=2.3cm -V fontsize=10pt -V colorlinks=true \
  -V linkcolor=black -V urlcolor=blue -o "$2" 2> /tmp/pandoc.err || { cat /tmp/pandoc.err >&2; exit 1; }
cat /tmp/pandoc.err >&2