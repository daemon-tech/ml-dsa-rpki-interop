"""Validate one re-signed full-corpus tree with one validator, offline, at a fixed clock.

usage: validate-full.py rpki-client|routinator /in/tree.tar /out   (env MLDSA_FIXED_UTC, /work = tmpfs)
The tree keeps the original publication URIs. rpki-client reads a pre-populated cache (-n);
Routinator fetches through a loopback rsync daemon whose modules stand in for the two RIR hosts.
Any other rsync host fails at once (no network). Writes native output, normalized records,
logs and metrics.json (wall time, peak memory) to /out.
"""
import json, os, shlex, shutil, subprocess, sys, tarfile, time
from pathlib import Path
validator, tree_tar, out = sys.argv[1], sys.argv[2], Path(sys.argv[3])
clock = os.environ["MLDSA_FIXED_UTC"]
work = Path("/work"); out.mkdir(parents=True, exist_ok=True)
MAP_RC = {"ripe/": "cache/rpki.ripe.net/repository/", "apnic/": "cache/rpki.apnic.net/repository/",
          "apnic-member/": "cache/rpki.apnic.net/member_repository/", "ta/": "cache/ta/ripe/", "tals/": "tals/"}
def shim(name):
    s = work / f"{name}-clock"
    s.write_text("#!/bin/sh\n" f"export TZ=UTC FAKETIME={shlex.quote(clock)} FAKETIME_DONT_FAKE_MONOTONIC=1\n"
                 "export LD_PRELOAD=/usr/lib/x86_64-linux-gnu/faketime/libfaketime.so.1\n" f'exec /lab/runtime/{name} "$@"\n')
    s.chmod(0o755); return str(s)

t0 = time.time(); files = 0
with tarfile.open(tree_tar) as t:
    for m in t:
        if not m.isfile(): continue
        data = t.extractfile(m).read(); files += 1
        if validator == "rpki-client":
            pre = next(k for k in MAP_RC if m.name.startswith(k)); dest = work / (MAP_RC[pre] + m.name[len(pre):])
        else:
            dest = work / "tree" / m.name
        dest.parent.mkdir(parents=True, exist_ok=True); dest.write_bytes(data)
if validator == "rpki-client":   # APNIC TA is also needed in the TA directory
    src = work / "cache/rpki.apnic.net/repository/apnic-rpki-root-iana-origin.cer"
    (work / "cache/ta/apnic").mkdir(parents=True, exist_ok=True); shutil.copyfile(src, work / "cache/ta/apnic" / src.name)
    tals = work / "tals"
else:
    tals = work / "tree/tals"
extract_s = round(time.time() - t0, 1)

def tree_rss(pid):
    kids = {}
    for d in os.listdir("/proc"):
        if d.isdigit():
            try:
                st = open(f"/proc/{d}/stat").read(); ppid = int(st.rsplit(")", 1)[1].split()[1]); kids.setdefault(ppid, []).append(int(d))
            except Exception: pass
    total, stack = 0, [pid]
    while stack:
        p = stack.pop(); stack += kids.get(p, [])
        try:
            for line in open(f"/proc/{p}/status"):
                if line.startswith("VmRSS:"): total += int(line.split()[1]); break
        except Exception: pass
    return total

def run(cmd, env, logname):
    with open(work / logname, "w") as lg:   # log on tmpfs; a bind-mounted log slows the validator
        start = time.time(); p = subprocess.Popen(cmd, env=env, stdout=lg, stderr=subprocess.STDOUT); peak = 0
        while True:
            r = os.wait4(p.pid, os.WNOHANG)
            if r[0]: break
            peak = max(peak, tree_rss(p.pid)); time.sleep(0.25)
        wall = time.time() - start; status, ru = r[1], r[2]
    import gzip
    with open(work / logname, "rb") as src_log, gzip.open(out / (logname + ".gz"), "wb", 6) as dst_log:
        shutil.copyfileobj(src_log, dst_log)
    return {"exit": os.waitstatus_to_exitcode(status), "wall_seconds": round(wall, 1), "peak_tree_rss_mib": round(peak / 1024, 1),
            "max_single_process_rss_mib": round(ru.ru_maxrss / 1024, 1), "user_cpu_seconds": round(ru.ru_utime, 1),
            "system_cpu_seconds": round(ru.ru_stime, 1), "log": logname + ".gz", "memory_sampling": "sum of VmRSS over the validator process tree every 0.25 s"}

env = dict(os.environ)
if validator == "rpki-client":
    (work / "out").mkdir()
    cmd = [shim("rpki-client"), "-x", "-n", "-d", str(work / "cache"), "-t", str(tals / "ripe.tal"), "-t", str(tals / "apnic.tal"),
           "-j", "-v", str(work / "out")]
    m = run(cmd, env, "rpki-client.log")
    raw = out / "rpki-client.json"; shutil.copyfile(work / "out/json", raw); adapter = "adapt-rpki-client.py"
else:
    port = 28873; mods = {"ripe-repo": "ripe", "ripe-ta": "ta", "apnic-repo": "apnic", "apnic-member": "apnic-member"}
    conf = work / "rsyncd.conf"
    conf.write_text("use chroot = false\nread only = true\n" + "".join(f"[{k}]\npath = {work / 'tree' / v}\n" for k, v in mods.items()))
    wrapper = work / "rsync-wrapper.py"
    wrapper.write_text("#!/usr/bin/env python3\nimport os, sys\n"
        f"P = 'rsync://127.0.0.1:{port}/'\n"
        "R = {'rsync://rpki.ripe.net/repository/': P + 'ripe-repo/', 'rsync://rpki.ripe.net/ta/': P + 'ripe-ta/',\n"
        "     'rsync://rpki.apnic.net/repository/': P + 'apnic-repo/', 'rsync://rpki.apnic.net/member_repository/': P + 'apnic-member/'}\n"
        "args = []\nfor a in sys.argv[1:]:\n"
        "    if a.startswith('rsync://'):\n"
        "        hit = [k for k in R if a.startswith(k)]\n"
        "        if not hit:\n"
        "            open('/work/offline-refusals.log', 'a').write(a + '\\n'); sys.stderr.write('offline: no local copy for ' + a + '\\n'); sys.exit(10)\n"
        "        a = R[hit[0]] + a[len(hit[0]):]\n"
        "    args.append(a)\n"
        "os.execv('/usr/bin/rsync', ['rsync', *args])\n")
    wrapper.chmod(0o755)
    rconf = work / "routinator.conf"; cache = work / "rcache"; cache.mkdir()
    rconf.write_text(f'repository-dir = "{cache}"\nno-rir-tals = true\nenable-aspa = true\n')
    daemon = subprocess.Popen(["/usr/bin/rsync", "--daemon", "--no-detach", f"--port={port}", f"--config={conf}"],
                              stdout=open(out / "rsyncd.log", "w"), stderr=subprocess.STDOUT)
    time.sleep(1.5)
    env["PQC_RPKI_EXPERIMENTAL"] = "1"
    cmd = [shim("routinator"), "--config", str(rconf), "-v", "--repository-dir", str(cache), "--no-rir-tals",
           "--extra-tals-dir", str(tals), "--disable-rrdp", "--allow-dubious-hosts", "--rsync-command", str(wrapper),
           "vrps", "--format", "json", "--output", str(work / "vrps.json")]
    m = run(cmd, env, "routinator.log")
    daemon.terminate(); daemon.wait(timeout=10)
    raw = out / "routinator.json"; shutil.copyfile(work / "vrps.json", raw); adapter = "adapt_routinator.py"
    refused = work / "offline-refusals.log"
    if refused.exists(): shutil.copyfile(refused, out / "offline-refusals.log")
    m["offline_rsync_refusals"] = len(refused.read_text().splitlines()) if refused.exists() else 0
norm = out / f"{validator}-normalized.json"
a = subprocess.run([sys.executable, "-B", f"/tools/{adapter}", str(raw), str(norm)], capture_output=True, text=True)
m.update({"validator": validator, "clock_utc": clock, "tree_files": files, "extract_seconds": extract_s, "adapter_exit": a.returncode,
          "adapter_stderr": a.stderr[-2000:], "network": "none (container) + offline rsync wrapper"})
if a.returncode == 0:
    n = json.loads(norm.read_text()); m["vrps"] = len(n.get("vrps", [])); m["aspas"] = len(n.get("aspas", []))
(out / "metrics.json").write_text(json.dumps(m, indent=1) + "\n")
print(json.dumps(m))