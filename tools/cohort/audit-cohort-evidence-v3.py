"""Read-only evidence audit of the locked cohort (v3: adds the case 01 trust-anchor fix and negative tests); no corpus access or network."""
import hashlib
import ipaddress
import json
from pathlib import Path
import sys

root = Path(sys.argv[1])
clock = "2026-12-04T12:00:00Z"
def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def keys(payload):
    vrps = [(str(ipaddress.ip_network(r["prefix"], strict=True)), r["max_length"], r["asn"])
            for r in payload["vrps"]]
    aspas = [(r["customer_asn"], tuple(sorted(r["providers"]))) for r in payload["aspas"]]
    return set(vrps), set(aspas)
def status(path):
    return path.read_text(encoding="utf-8-sig").splitlines() if path.exists() else []
def verify(point, label, slug, expected):
    s = []
    observed_clock = read(point / f"{label}-{slug}-experimental_vrps.json")["metadata"]["generatedTime"]
    if observed_clock != clock:
        raise ValueError(f"{point.name} {label}: unexpected time {observed_clock}")
    for validator in ("rpki-client", "routinator"):
        name = f"{validator}-{slug}"
        report = read(point / f"{label}-compare-{name}.json")
        normalized = point / f"{label}-{name}.json"
        if report["left_input_sha256"] != sha(expected) or report["right_input_sha256"] != sha(normalized):
            raise ValueError(f"{point.name} {label} {name}: input checksum mismatch")
        if report["status"] != "pass" or keys(read(expected)) != keys(read(normalized)):
            raise ValueError(f"{point.name} {label} {name}: result mismatch")
        s.append([report["checks"][k]["right_canonical_sha256"] for k in ("vrps", "aspas")])
    if s[0] != s[1]:
        raise ValueError(f"{point.name} {label}: canonical hash disagreement")
    return s[0]

selection = root / "evidence" / "cohort" / "cohort-selection-v2-local.json"
if sha(selection) != "9f17b18ddbd72fbf5a8e71fcffc23c2520adea010a02931f970d00fbf0a8e753":
    raise ValueError("locked selection changed")
selected = read(selection)["first_candidates"]
rows = []
for i, candidate in enumerate(selected, 1):
    point = root / "evidence" / "cohort" / "points" / f"point-{i:02d}"
    closure, = read(point / "closure.json")["outcomes"]
    if closure["publication_point"] != candidate["publication_point"]:
        raise ValueError("wrong closure")
    expected = point / "source" / "pilot-expected.json"
    r = dict(case=point.name, stratum=candidate["stratum"],
             registry_path=candidate["publication_point"].split("/")[0],
             original_publication_point_files=candidate["files"],
             chain_ca_count=len(closure["chain"]),
             selected_source_object_count=len(closure["source_sha256"]),
             rsa=status(point / "rsa.status"), mldsa=status(point / "pq.status"))
    if expected.exists():
        r["expected_distinct_vrps"], r["expected_distinct_aspas"] = map(len, keys(read(expected)))
    if r["rsa"] == ["rsa_exit=0"]:
        r["canonical_sha256"] = verify(point, "rsa", "rsa", expected)
    correction = point / "rsa-as0-recheck"
    if correction.exists():
        r["rsa_as0_recheck"] = read(correction / "status.json")
        r["mldsa_as0"] = status(point / "pq-as0.status")
        if r["rsa_as0_recheck"] == {"rpki-client": 0, "routinator": 0}:
            clocks = read(point / "rsa-rsa-experimental_vrps.json")["metadata"]
            if clocks["generatedTime"] != clock:
                raise ValueError(f"{point.name}: RSA source time mismatch")
            reports = []
            for validator in ("rpki-client", "routinator"):
                observed = correction / f"{validator}.json"
                report = read(correction / f"compare-{validator}.json")
                if (report["status"] != "pass" or report["left_input_sha256"] != sha(expected)
                    or report["right_input_sha256"] != sha(observed)
                    or keys(read(expected)) != keys(read(observed))):
                    raise ValueError(f"{point.name}: corrected RSA evidence mismatch")
                reports.append([report["checks"][k]["right_canonical_sha256"] for k in ("vrps", "aspas")])
            if reports[0] != reports[1]:
                raise ValueError(f"{point.name}: corrected RSA hashes differ")
            r["canonical_sha256"] = reports[0]
    if r.get("mldsa_as0",r["mldsa"]) == ["pq_exit=0", "pq_exit=0"]:
        if "canonical_sha256" not in r:
            raise ValueError("successful PQ without successful RSA")
        for label in ("pq-a", "pq-b"):
            if verify(point, label, "ml-dsa-65", expected) != r["canonical_sha256"]:
                raise ValueError("PQ and RSA record hashes disagree")
        r["verified_matching"] = True
    else:
        r["verified_matching"] = False
    fix = root / "evidence" / "ripe-fix"
    if point.name == "point-01" and fix.exists():
        f = dict(evidence="evidence/ripe-fix", signers=["tools/sign/pilot-reissue-rsa-v2.py", "tools/sign/pilot-reissue-mldsa-v2.py"],
                 rsa=status(fix / "rsa.status"), mldsa=status(fix / "pq.status"),
                 original_v1_result_kept=dict(rsa=r["rsa"], mldsa=r["mldsa"]))
        if f["rsa"] == ["rsa_exit=0"]:
            f["canonical_sha256"] = verify(fix, "rsa", "rsa", expected)
            if f["mldsa"] == ["pq_exit=0", "pq_exit=0"]:
                for label in ("pq-a", "pq-b"):
                    if verify(fix, label, "ml-dsa-65", expected) != f["canonical_sha256"]:
                        raise ValueError("case 01 v2: PQ and RSA record hashes disagree")
                f["verified_matching"] = True
        r["v2_trust_anchor_fix"] = f
        r["verified_matching"] = bool(f.get("verified_matching"))
        r["verified_matching_basis"] = "v2 trust-anchor fixture fix (Amendment 2); v1 result was an RSA-control disagreement"
    rows.append(r)
neg = read(root / "evidence" / "negative-tests" / "RESULTS.json")
negative = dict(evidence="evidence/negative-tests/RESULTS.json", all_cells_as_expected=neg["all_cells_as_expected"],
                cells=sum(len(r["cells"]) for r in neg["runs"]),
                verdicts=sorted({(c["case"], c["verdict"]) for r in neg["runs"] for c in r["cells"]}))
print(json.dumps({"scope": "locked local cohort, not full corpus", "validation_time_utc": clock, "negative_tests": negative,
                  "locked_selection_sha256": sha(selection), "rows": rows}, indent=2))


