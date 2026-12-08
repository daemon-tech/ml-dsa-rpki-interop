"""Regenerate replay-kit/expected.json from the recorded study evidence (run from the repository root).
Sources: evidence/negative-tests/RESULTS.json (validator verdicts), evidence/stage4/ (AWS-LC results),
and the canonical synthetic hashes recorded in fixtures/synthetic/expected.json comparisons."""
import json
from pathlib import Path
V = "54a28b9d237315d455e0b643d5ab33a425d6a6067bceb88d5a1919e2b471b2f9"
A = "fdcd75722219ea3778d489ee43fa1883d64bc7d9b1e4c865e4bede5fbc5c7dde"
exp = {"synthetic": {f"{v}/{a}": {"status": "pass", "vrps": 2, "vrp_sha256": V, "aspas": 1, "aspa_sha256": A}
                     for v in ("rpki-client", "routinator") for a in ("rsa", "ml-dsa-65")},
       "negative": {}, "awslc": {}}
res = json.loads(Path("evidence/negative-tests/RESULTS.json").read_text(encoding="utf-8-sig"))
for c in next(r for r in res["runs"] if r["fixture"] == "synthetic")["cells"]:
    exp["negative"].setdefault(c["case"], {})[c["validator"]] = {"vrps": c["vrps_total"], "aspas": c["aspas_total"], "verdict": c["verdict"]}
def aws(src):
    d = Path("evidence/stage4") / src
    fails = sorted([l.split("\t")[:2] for l in (d / "failures.tsv").read_text().splitlines() if l.strip()])
    return {"objects": json.loads((d / "result.json").read_text())["objects"], "failures": fails}
exp["awslc"]["synthetic"] = aws("synthetic")
exp["awslc"]["sanity-rsa"] = aws("sanity-rsa-synthetic")
for case in exp["negative"]:
    exp["awslc"][f"neg-{case}"] = aws(f"neg-synthetic-{case}")
Path("replay-kit/expected.json").write_text(json.dumps(exp, indent=1, sort_keys=True) + "\n")
print(len(exp["negative"]), "negative cases;", len(exp["awslc"]), "AWS-LC sets")
