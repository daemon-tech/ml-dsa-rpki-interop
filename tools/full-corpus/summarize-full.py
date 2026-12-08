"""Collect Phase B results into evidence/full-corpus/RESULTS.json (reads local outputs; offline).

usage: summarize-full.py LOCALDIR EVIDENCEDIR
"""
import hashlib, json, sys
from pathlib import Path
L, E = Path(sys.argv[1]), Path(sys.argv[2])
rd = lambda p: json.loads(Path(p).read_text())
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.hexdigest()
def cmp_row(p):
    c = rd(p); v, a = c["checks"]["vrps"], c["checks"]["aspas"]
    return {"status": c["status"], "vrps": v["right_count"], "vrp_sha256": v["right_canonical_sha256"], "vrps_only_left": len(v["left_only"]),
            "vrps_only_right": len(v["right_only"]), "aspas": a["right_count"], "aspa_sha256": a["right_canonical_sha256"],
            "aspas_only_left": len(a["left_only"]), "aspas_only_right": len(a["right_only"])}
base = rd(L / "baseline/baseline-self-compare.json")["checks"]
res = {"clock_utc": "2026-12-04 03:00:00", "baseline": {"source": "Paper 1 rpki-client 9.9 on the unmodified snapshot",
       "native_sha256": sha(L / "baseline/original-rpki-client-9.9.json"), "vrps": base["vrps"]["left_count"],
       "vrp_sha256": base["vrps"]["left_canonical_sha256"], "aspas": base["aspas"]["left_count"], "aspa_sha256": base["aspas"]["left_canonical_sha256"]},
       "trees": {}, "checksums": {}}
for mode in ("rsa", "mldsa65"):
    d = L / mode
    if not (d / "summary.json").exists(): continue
    t = {"signer": rd(d / "summary.json"), "tree_tar_sha256": sha(d / "tree.tar"), "tree_tar_bytes": (d / "tree.tar").stat().st_size, "runs": {}}
    res["checksums"][f"local/{mode}/tree.tar"] = t["tree_tar_sha256"]
    res["checksums"][f"local/{mode}/ledger.jsonl"] = sha(d / "ledger.jsonl")
    for v in sorted(d.glob("validate-*")):
        m = rd(v / "metrics.json") if (v / "metrics.json").exists() else None
        name = v.name.removeprefix("validate-"); val = name.rsplit("-", 1)[0]
        row = {"metrics": m}
        if (v / "compare-vs-baseline.json").exists(): row["vs_baseline"] = cmp_row(v / "compare-vs-baseline.json")
        for f in (f"{val}.json", f"{val}-normalized.json"):
            if (v / f).exists(): res["checksums"][f"local/{mode}/{v.name}/{f}"] = sha(v / f)
        t["runs"][name] = row
    for c in sorted(d.glob("compare-cross-validator-*.json")):
        t[c.stem] = cmp_row(c)
    res["trees"][mode] = t
sz = {k: rd(E / f"sizes-{k}.json") for k in ("original", "rsa", "mldsa65") if (E / f"sizes-{k}.json").exists()}
p1 = {"mldsa65_liboqs_oid_object_bytes": 1396447081, "mldsa65_liboqs_oid_snapshot_xml": 1885768114, "mldsa65_liboqs_oid_snapshot_gzip6": 1317181435}
if "original" in sz:
    o = sz["original"]["total"]
    res["sizes"] = {"paper1_mldsa65_liboqs_oid": p1, "trees": {}}
    for k, s in sz.items():
        tt = s["total"]
        res["sizes"]["trees"][k] = {**tt, "object_ratio_vs_original": round(tt["object_bytes"] / o["object_bytes"], 3),
            "snapshot_xml_ratio_vs_original": round(tt["snapshot_xml_bytes"] / o["snapshot_xml_bytes"], 3),
            "gzip6_ratio_vs_original": round(tt["snapshot_gzip6_bytes"] / o["snapshot_gzip6_bytes"], 3), "by_type": s["by_type"]}
    res["sizes"]["paper1_ratios"] = {"object": round(p1["mldsa65_liboqs_oid_object_bytes"] / o["object_bytes"], 3),
                                     "gzip6": round(p1["mldsa65_liboqs_oid_snapshot_gzip6"] / o["snapshot_gzip6_bytes"], 3)}
(E / "RESULTS.json").write_text(json.dumps(res, indent=1) + "\n")
print(json.dumps({m: {r: (v.get("vs_baseline") or {}).get("status") for r, v in t["runs"].items()} for m, t in res["trees"].items()}))