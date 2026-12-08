"""Summarize the validator runs of the replay kit as JSON on stdout (canonical payload hashes per cell,
payload counts and verdict per negative case and validator, input checks)."""
import hashlib, json
from pathlib import Path
out = {"synthetic": {}, "negative": {}, "negative_inputs_verified": True}
for v in ("rpki-client", "routinator"):
    for a in ("rsa", "ml-dsa-65"):
        c = json.loads(Path(f"/tmp/validation/compare-{v}-{a}.json").read_text())
        out["synthetic"][f"{v}/{a}"] = {"status": c["status"],
            "vrps": c["checks"]["vrps"]["right_count"], "vrp_sha256": c["checks"]["vrps"]["right_canonical_sha256"],
            "aspas": c["checks"]["aspas"]["right_count"], "aspa_sha256": c["checks"]["aspas"]["right_canonical_sha256"]}
res = json.loads(Path("/out/RESULTS-kit.json").read_text())
ev = len(res["expected"]["vrps"]); ea = len(res["expected"]["aspas"])
for r in res["results"]:
    case_dir = Path("/cases") / r["case"]
    for rel, want in r["fixture_files_sha256"].items():
        if hashlib.sha256((case_dir / rel).read_bytes()).hexdigest() != want:
            out["negative_inputs_verified"] = False
    cell = {}
    for v in ("rpki-client", "routinator"):
        p = r[v]["payload"]
        if p is None:
            cell[v] = {"exit": r[v]["exit"], "verdict": "NO_OUTPUT"}; continue
        exact = p["expected_vrps_present"] == ev == p["vrps_total"] and p["expected_aspas_present"] == ea == p["aspas_total"]
        verdict = "PASS_EXACT" if exact else ("REJECTED" if p["expected_vrps_present"] < ev else "ACCEPTED")
        cell[v] = {"exit": r[v]["exit"], "vrps": p["vrps_total"], "aspas": p["aspas_total"], "verdict": verdict}
    out["negative"][r["case"]] = cell
out["versions"] = res["versions"]; out["binary_sha256"] = res["binary_sha256"]
print(json.dumps(out, indent=1, sort_keys=True))
