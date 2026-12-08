"""Summarize Stage 4 (AWS-LC ML-DSA-65 verification) and compare with the expectations and with the
validator verdicts of the negative tests. JSON only; no cryptography here.
usage: summarize-stage4.py REPO_ROOT  (reads evidence/stage4, writes evidence/stage4/STAGE4.json)"""
import glob, json, os, sys
root = sys.argv[1]; s4 = os.path.join(root, "evidence", "stage4")
def load(name):
    r = json.load(open(os.path.join(s4, name, "result.json")))
    f = [l.rstrip("\n").split("\t") for l in open(os.path.join(s4, name, "failures.tsv")) if l.strip()]
    return r, f
EXPECT = {  # case -> (expected failing check, object role)
    "a-roa-signature-byte": "cms:signature", "b-ca-signature-byte": "certificate:signature",
    "c-oid-ml-dsa-44": "cms:signature", "d-parameters-null": "cms:signature",
    "e-econtent-byte": "cms:message-digest", "f-manifest-hash-mismatch": "manifest:file-hash", "positive": None}
out = {"verifier": None, "sets": {}, "negative": [], "agreement": {}}
# positive sets: every check must pass
for name in ["synthetic"] + ["cohort-01-ripe-fix"] + [f"cohort-0{i}" for i in range(2, 9)]:
    r, f = load(name); out["verifier"] = r["verifier"]
    out["sets"][name] = {"objects": r["objects"], "all_checks_pass": r["objects_all_checks_pass"],
                         "checks": sum(v["pass"] + v["fail"] for v in r["checks"].values()),
                         "failed_checks": len(f), "expected": "all pass", "as_expected": len(f) == 0 and r["objects"] == r["objects_all_checks_pass"]}
r, f = load("sanity-rsa-synthetic")
sig_fail = sum(v["fail"] for k, v in r["checks"].items() if k != "manifest:file-hash")
out["sets"]["sanity-rsa-synthetic"] = {"objects": r["objects"], "objects_with_a_failed_check": r["objects_with_a_failed_check"],
    "signature_and_digest_checks_failed": sig_fail, "checks": r["checks"],
    "expected": "every RSA object rejected by the ML-DSA-65 policy (SHA-256 manifest file hashes still match)",
    "as_expected": r["objects_with_a_failed_check"] == r["objects"] and all(v["pass"] == 0 for k, v in r["checks"].items() if k != "manifest:file-hash")}
# full corpus: failures must be exactly the issuer-key gaps of the objects signed under placeholder keys
if os.path.exists(os.path.join(s4, "full-corpus", "result.json")):
    r, f = load("full-corpus")
    led = os.path.join(root, "evidence", "full-corpus", "local", "mldsa65", "ledger.jsonl")
    orphans = {j["path"] for j in map(json.loads, open(led)) if j["status"] == "reissued_unreachable_placeholder_issuer"}
    failed = {x[0] for x in f}; kinds = sorted({x[1] for x in f})
    out["sets"]["full-corpus"] = {"objects": r["objects"], "all_checks_pass": r["objects_all_checks_pass"],
        "objects_with_a_failed_check": r["objects_with_a_failed_check"],
        "checks": sum(v["pass"] + v["fail"] for v in r["checks"].values()), "per_check": r["checks"],
        "failed_check_kinds": kinds, "placeholder_issuer_objects_in_ledger": len(orphans),
        "failed_objects_equal_placeholder_set": failed == orphans,
        "expected": "all checks pass except the missing issuer key of the 3,004 objects whose issuer is not in the snapshot",
        "as_expected": failed == orphans and all(k.endswith(":issuer-key") for k in kinds)}
# negatives vs validators
res = json.load(open(os.path.join(root, "evidence", "negative-tests", "RESULTS.json")))
verdict = {(run["fixture"], c["case"], c["validator"]): c["verdict"] for run in res["runs"] for c in run["cells"]}
agree = total = 0
for fx in ("synthetic", "cohort02"):
    for cd in sorted(glob.glob(os.path.join(root, "evidence", "negative-tests", fx, "cases", "*"))):
        case = os.path.basename(cd); r, f = load(f"neg-{fx}-{case}")
        mut = json.load(open(os.path.join(cd, "mutation.json"))) if os.path.exists(os.path.join(cd, "mutation.json")) else {}
        target = (mut.get("mutation") or {}).get("target")
        exp = EXPECT[case]
        if exp is None: ok = len(f) == 0
        else: ok = len(f) == 1 and f[0][1] == exp and (target is None or f[0][0] == target)
        aws = "ACCEPTED" if not f else "REJECTED"
        cell = {"fixture": fx, "case": case, "mutation_target": target, "awslc_failures": f, "expected_check": exp,
                "awslc_verdict": aws, "as_expected": ok}
        for v in ("rpki-client", "routinator"):
            vv = verdict.get((fx, case, v)); cell[v] = vv
            if vv is not None:
                total += 1; agree += (vv == aws) or (case == "positive" and vv == "PASS_EXACT" and aws == "ACCEPTED")
        out["negative"].append(cell)
out["agreement"] = {"validator_cells": total, "agree": agree,
    "negative_cases_as_expected": sum(c["as_expected"] for c in out["negative"]), "negative_cases": len(out["negative"]),
    "sets_as_expected": sum(v["as_expected"] for v in out["sets"].values()), "sets": len(out["sets"])}
json.dump(out, open(os.path.join(s4, "STAGE4.json"), "w"), indent=1)
print(json.dumps(out["agreement"]))
for c in out["negative"]: print(c["fixture"], c["case"], c["awslc_verdict"], c["rpki-client"], c["routinator"], c["as_expected"])