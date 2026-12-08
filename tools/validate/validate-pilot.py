"""Four exploratory validator cells against the same laboratory fixture semantics."""
import importlib.util
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path
lab = Path("/lab")
work = Path("/tmp/validation")
work.mkdir()
sys.path.insert(0, str(lab / "tools"))
from composite_rp_matrix import prepare_cache
source_path = lab / "tools/routinator_experimental_matrix.py"
marker = '"no-rir-tals = true\\n"'
source = source_path.read_text()
assert source.count(marker) == 1
namespace = {"__name__": "upstream_routinator", "__file__": str(source_path)}
exec(compile(source.replace(marker, '"no-rir-tals = true\\n" "enable-aspa = true\\n"'),
             str(source_path), "exec"), namespace)

clock = os.environ.get("MLDSA_FIXED_UTC")
def executable(name):
    target = "/lab/runtime/" + name
    if not clock:
        return target
    shim = work / (name + "-clock")
    shim.write_text(
        "#!/bin/sh\n"
        f"export TZ=UTC FAKETIME={shlex.quote(clock)} FAKETIME_DONT_FAKE_MONOTONIC=1\n"
        "export LD_PRELOAD=/usr/lib/x86_64-linux-gnu/faketime/libfaketime.so.1\n"
        f'exec {target} "$@"\n'
    )
    shim.chmod(0o700)
    return str(shim)

errors = []
for slug in os.environ.get("MLDSA_ALGORITHMS", "rsa").split(","):
    fixture = Path("/fixtures") / slug
    rp = work / ("rpki-client-" + slug)
    rp.mkdir()
    prepare_cache(fixture, rp / "cache", "ca.cer")
    out = rp / "out"
    out.mkdir()
    process = subprocess.run(
        [executable("rpki-client"), "-x", "-n", "-d", str(rp / "cache"),
         "-t", str(fixture / "test.tal"), "-j", "-vv", str(out)],
        capture_output=True, timeout=60,
    )
    (rp / "stderr.log").write_bytes(process.stderr)
    (rp / "stdout.log").write_bytes(process.stdout)
    if process.returncode:
        errors.append(("rpki-client-" + slug, process.returncode))
    result = namespace["run_case"](
        Path(executable("routinator")), fixture, slug, True, work, 28873,
    )
    if result["returncode"]:
        errors.append(("routinator-" + slug, result["returncode"]))
    for label, raw, script in (
        ("rpki-client", out / "json", "adapt-rpki-client.py"),
        ("routinator", work / (slug + "-experimental") / "vrps.json", "adapt_routinator.py"),
    ):
        normalized = work / f"{label}-{slug}.json"
        p = subprocess.run([sys.executable, "-B", "/tools/" + script, raw, normalized], timeout=20)
        if p.returncode:
            errors.append((f"adapter-{label}-{slug}", p.returncode))
            continue
        p = subprocess.run([sys.executable, "-B", "/tools/compare-payloads.py", "--require-nonempty",
                            "/tools/stage1-expected.json", normalized], capture_output=True, timeout=20)
        (work / f"compare-{label}-{slug}.json").write_bytes(p.stdout)
        if p.returncode:
            errors.append((f"compare-{label}-{slug}", p.returncode))
print(json.dumps({"errors": errors, "validator_clock_utc": clock, "scope": "locked production-derived local fixture; pruned study hierarchy"}))
sys.exit(bool(errors))

