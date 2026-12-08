"""Compare the replay outputs with replay-kit/expected.json. Prints a JSON report; exit 0 only if all match."""
import json, sys
from pathlib import Path
exp = json.loads(Path("replay-kit/expected.json").read_text())
val = json.loads(Path("validators.json").read_text())
problems = []
for cell, want in exp["synthetic"].items():
    got = val["synthetic"].get(cell)
    if got != want: problems.append(f"synthetic {cell}: expected {want}, got {got}")
for case, want in exp["negative"].items():
    for v, w in want.items():
        g = val["negative"].get(case, {}).get(v, {})
        g = {k: g.get(k) for k in ("vrps", "aspas", "verdict")}
        if g != w: problems.append(f"negative {case} {v}: expected {w}, got {g}")
if not val["negative_inputs_verified"]: problems.append("negative-case input hashes do not match mutation.json")
aws = {}
for d in sorted(Path("awslc").iterdir()):
    if (d / "extract.err").stat().st_size: problems.append(f"awslc {d.name}: extractor wrote to stderr")
    fails = sorted([l.split("\t")[:2] for l in (d / "failures.tsv").read_text().splitlines() if l.strip()])
    r = json.loads((d / "result.json").read_text() or "{}")
    aws[d.name] = {"objects": r.get("objects"), "failures": fails}
    if aws[d.name] != exp["awslc"].get(d.name): problems.append(f"awslc {d.name}: expected {exp['awslc'].get(d.name)}, got {aws[d.name]}")
report = {"pass": not problems, "problems": problems, "synthetic": val["synthetic"], "negative": val["negative"],
          "awslc": aws, "validator_versions": val["versions"], "validator_binary_sha256": val["binary_sha256"]}
print(json.dumps(report, indent=1, sort_keys=True))
sys.exit(0 if not problems else 1)
