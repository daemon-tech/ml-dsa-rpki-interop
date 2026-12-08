"""Check a full-corpus reconstruction against replay-kit/full-corpus-expected.json.

usage: full-corpus-check.py WORKDIR EXPECTED.json [verify]
WORKDIR holds src/ (archive), verify.json, sizes-*.json and <mode>/validate-<validator>/ outputs.
With "verify" only the archive checks run. Prints a JSON report; exit 0 only if every check passes.
"""
import hashlib, json, runpy, sys
from pathlib import Path

w, exp = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text())
only_verify = sys.argv[3:] == ["verify"]
checks = []


def check(name, ok, **detail):
    checks.append({"check": name, "pass": bool(ok), **detail})


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


a = exp["archive"]
got = sha(w / "src/ripe-apnic-original.tar.gz")
check("archive SHA-256 equals the published value", got == a["archive_sha256"], got=got, want=a["archive_sha256"])
got = sha(w / "src/dataset-manifest.sha256")
check("dataset manifest SHA-256 equals the published value", got == a["dataset_manifest_sha256"], got=got,
      want=a["dataset_manifest_sha256"])
v = json.loads((w / "verify.json").read_text())
check("every archive file matches the dataset manifest", v.get("verified") and v.get("archive_files") == a["files"]
      and v.get("total_bytes") == a["bytes"], files=v.get("archive_files"), bytes=v.get("total_bytes"),
      mismatches=v.get("hash_mismatches"), missing=v.get("missing_from_archive"), extra=v.get("extra_in_archive"))

if not only_verify:
    cp = runpy.run_path(str(w / "kit/tools/validate/compare-payloads.py"), run_name="compare_payloads")
    e = exp["payloads"]
    canon = {}
    for mode in ("rsa", "mldsa65"):
        s = json.loads((w / mode / "summary.json").read_text())
        check(f"{mode}: objects written", s.get("objects_written") == exp["objects_written"],
              got=s.get("objects_written"), want=exp["objects_written"])
        for val in ("rpki-client", "routinator"):
            d = w / mode / f"validate-{val}"
            name = f"{mode} / {val}"
            try:
                m = json.loads((d / "metrics.json").read_text())
                parsed, _ = cp["read_artifact"](d / f"{val}-normalized.json")
            except (OSError, ValueError) as err:
                check(f"{name}: normalized output readable", False, error=str(err))
                continue
            vh, ah = cp["digest"](parsed["vrps"]), cp["digest"](parsed["aspas"])
            nv, na = sum(parsed["vrps"].values()), sum(parsed["aspas"].values())
            canon[name] = (vh, ah)
            check(f"{name}: validator exit 0", m.get("exit") == 0, exit=m.get("exit"))
            check(f"{name}: VRP count and canonical SHA-256", nv == e["vrps"] and vh == e["vrp_canonical_sha256"],
                  count=nv, sha256=vh)
            check(f"{name}: ASPA count and canonical SHA-256", na == e["aspas"] and ah == e["aspa_canonical_sha256"],
                  count=na, sha256=ah)
            check(f"{name}: no duplicate payload rows", all(c == 1 for c in parsed["vrps"].values())
                  and all(c == 1 for c in parsed["aspas"].values()))
    check("all four runs agree with each other", len(set(canon.values())) == 1 and len(canon) == 4, runs=len(canon))
    tol = exp["sizes"]["relative_tolerance"]

    def totals(label):
        s = json.loads((w / f"sizes-{label}.json").read_text())["sources"]
        return {k: sum(x[k] for x in s.values()) for k in ("object_bytes", "snapshot_xml_bytes", "snapshot_gzip6_bytes")}

    orig = totals("original")
    for k, want in exp["sizes"]["original"].items():
        check(f"original: {k} equals the earlier report", orig[k] == want, got=orig[k], want=want)
    for mode in ("rsa", "mldsa65"):
        t = totals(mode)
        for k, ref in exp["sizes"]["ratios"][mode].items():
            r = t[k] / orig[k]
            check(f"{mode}: {k} ratio within {tol:.1%} of the recorded ratio", abs(r / ref - 1) <= tol,
                  ratio=round(r, 4), recorded=ref, bytes=t[k])

ok = all(c["pass"] for c in checks)
print(json.dumps({"pass": ok, "checks": checks}, indent=1))
sys.exit(0 if ok else 1)
