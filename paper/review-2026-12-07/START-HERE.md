# Paper files, version 1.0.0 (December 2026)

| File | Contents |
| --- | --- |
| `ml-dsa-rpki-interop.pdf` | The paper, built from `ml-dsa-rpki-interop.md` with `tools/paper/build-pdf.sh` (pandoc 3.6, XeLaTeX, image `pandoc/latex:3.6`). |
| `ml-dsa-rpki-interop.md` | Source of the PDF, identical to `paper/ml-dsa-rpki-interop.md` at the time of the build. |
| `Results.csv` | The numbers of Tables 1 to 6 and the full-corpus reconstruction in one machine-readable file, with the evidence file each value comes from. |
| `SHA256SUMS.txt` | SHA-256 of the files above. |

To replay the synthetic results from source, run `sh replay-kit/replay.sh` in the repository; to reconstruct the full-corpus results from the snapshot archive, run `sh replay-kit/full-corpus.sh ARCHIVE_DIR` (see `replay-kit/README.md`). All other evidence is under `evidence/`; `docs/REPRODUCIBILITY.md` lists what can be repeated and how.


