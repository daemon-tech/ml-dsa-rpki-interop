"""Run patched rpki-client (-x) and Routinator (PQC_RPKI_EXPERIMENTAL=1) on every case under /cases.

usage: run-validators.py LABEL   (env MLDSA_FIXED_UTC, mounts: /cases ro, /tools ro, /expected.json ro, /out rw)
Writes /out/<case>/{rpki-client,routinator}/... and /out/RESULTS-<LABEL>.json.
"""
import json, os, shlex, subprocess, sys, hashlib
from pathlib import Path
sys.path.insert(0, "/lab/tools")
from composite_rp_matrix import prepare_cache

label = sys.argv[1]
clock = os.environ["MLDSA_FIXED_UTC"]
src = Path("/lab/tools/routinator_experimental_matrix.py").read_text()
marker = '"no-rir-tals = true\\n"'
assert src.count(marker) == 1
ns = {"__name__": "upstream_routinator", "__file__": "/lab/tools/routinator_experimental_matrix.py"}
exec(compile(src.replace(marker, '"no-rir-tals = true\\n" "enable-aspa = true\\n"'), ns["__file__"], "exec"), ns)
out_root = Path("/out")
expected = json.loads(Path("/expected.json").read_text())
key_v = lambda r: (r["prefix"], r["max_length"], r["asn"])
key_a = lambda r: (r["customer_asn"], tuple(sorted(r["providers"])))
EV = {key_v(r) for r in expected["vrps"]}
EA = {key_a(r) for r in expected["aspas"]}


def shim(name, work):
    s = work / (name + "-clock")
    s.write_text("#!/bin/sh\n" f"export TZ=UTC FAKETIME={shlex.quote(clock)} FAKETIME_DONT_FAKE_MONOTONIC=1\n"
                 "export LD_PRELOAD=/usr/lib/x86_64-linux-gnu/faketime/libfaketime.so.1\n"
                 f'exec /lab/runtime/{name} "$@"\n')
    s.chmod(0o700)
    return str(s)


def normalize(raw, script, dest):
    p = subprocess.run([sys.executable, "-B", "/tools/" + script, str(raw), str(dest)], capture_output=True, text=True, timeout=30)
    if p.returncode:
        return None, p.stderr.strip()[-500:]
    return json.loads(dest.read_text()), ""


def payload(norm):
    if norm is None:
        return None
    v = {key_v(r) for r in norm["vrps"]}
    a = {key_a(r) for r in norm["aspas"]}
    return {"vrps_total": len(v), "aspas_total": len(a), "expected_vrps_present": len(v & EV), "expected_aspas_present": len(a & EA),
            "unexpected_vrps": sorted(map(list, v - EV)), "unexpected_aspas": [list(x) for x in sorted(a - EA)]}


def lines(text, needles):
    return [l for l in text.splitlines() if any(n in l for n in needles) and "using cache" not in l and "support is experimental" not in l][:15]


results = []
port = 28873
for case_dir in sorted(p for p in Path("/cases").iterdir() if p.is_dir()):
    case = case_dir.name
    m = json.loads((case_dir / "mutation.json").read_text())
    target = (m.get("mutation") or {}).get("target") or ""
    needles = [Path(target).name, Path(m["target_roa"]).name, Path(m.get("ca_holding_roa") or "x").name] if target else [Path(m["target_roa"]).name]
    needles = [n for n in needles if n] + ["rror", "nvalid", "reject", "ignor", "verif", "failed", "hash", "signature", "algorithm", "parameter"]
    work = out_root / case
    work.mkdir(parents=True)
    row = {"case": case, "mutation": m.get("mutation"), "fixture_files_sha256": m["files"]}
    # rpki-client
    rp = work / "rpki-client"
    rp.mkdir()
    prepare_cache(case_dir, rp / "cache", "ca.cer")
    (rp / "out").mkdir()
    cmd = [shim("rpki-client", rp), "-x", "-n", "-d", str(rp / "cache"), "-t", str(case_dir / "test.tal"), "-j", "-vv", str(rp / "out")]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    (rp / "stderr.log").write_text(p.stderr)
    (rp / "stdout.log").write_text(p.stdout)
    norm, err = normalize(rp / "out" / "json", "adapt-rpki-client.py", rp / "normalized.json") if (rp / "out" / "json").exists() else (None, "no json output")
    row["rpki-client"] = {"exit": p.returncode, "command": ["/lab/runtime/rpki-client"] + cmd[1:], "normalize_error": err,
                          "payload": payload(norm), "log_lines": lines(p.stderr, needles)}
    # routinator
    rt = work / "routinator"
    rt.mkdir()
    r = ns["run_case"](Path(shim("routinator", rt)), case_dir, "ml-dsa-65", True, rt, port)
    port += 1
    c = rt / "ml-dsa-65-experimental"
    log = (c / "routinator.log").read_text() if (c / "routinator.log").exists() else ""
    norm, err = normalize(c / "vrps.json", "adapt_routinator.py", rt / "normalized.json") if (c / "vrps.json").exists() else (None, "no json output")
    row["routinator"] = {"exit": r["returncode"], "env": {"PQC_RPKI_EXPERIMENTAL": "1"},
                         "command": "routinator --config <case>/routinator.conf -vv --repository-dir <case>/cache --no-rir-tals --extra-tals-dir <case>/tals --disable-rrdp --allow-dubious-hosts --log-repository-issues --rsync-command <case>/rsync-wrapper.py vrps --complete --format json --output <case>/vrps.json (enable-aspa = true in config)",
                         "normalize_error": err, "payload": payload(norm), "log_lines": lines(log, needles)}
    results.append(row)

ver = lambda c: (subprocess.run(c, capture_output=True, text=True).stdout or "").strip()
summary = {"label": label, "validation_clock_utc": clock, "expected": expected,
           "versions": {"rpki-client": ver(["/lab/runtime/rpki-client", "-V"]) or subprocess.run(["/lab/runtime/rpki-client", "-V"], capture_output=True, text=True).stderr.strip(),
                        "routinator": ver(["/lab/runtime/routinator", "--version"])},
           "binary_sha256": {n: hashlib.sha256(Path("/lab/runtime/" + n).read_bytes()).hexdigest() for n in ("rpki-client", "routinator")},
           "results": results}
(out_root / f"RESULTS-{label}.json").write_text(json.dumps(summary, indent=2, default=str) + "\n")
for r in results:
    print(r["case"], {v: (r[v]["exit"], r[v]["payload"] and (r[v]["payload"]["vrps_total"], r[v]["payload"]["aspas_total"])) for v in ("rpki-client", "routinator")})
