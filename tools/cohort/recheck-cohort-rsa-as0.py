import json
from pathlib import Path
import subprocess
import sys
root = Path("/work")
tools = root/"tools"/"validate"
def run(*args, report):
    p = subprocess.run([sys.executable,"-B",*(str(x) for x in args)],capture_output=True,timeout=60)
    with report.open("xb") as f: f.write(p.stdout)
    if p.stderr:
        (report.with_suffix(".err")).write_bytes(p.stderr)
    return p.returncode
for key in ("point-07","point-08"):
    point = root/"evidence"/"cohort"/"points"/key
    evidence = point/"rsa-as0-recheck"
    evidence.mkdir()
    statuses = {}
    for tool, app, inp in (
        ("rpki-client","adapt-rpki-client.py","rsa-rpki-client-rsa_out_json"),
        ("routinator","adapt_routinator.py","rsa-rsa-experimental_vrps.json"),
    ):
        out = evidence/f"{tool}.json"
        rc = run(tools/app, point/inp, out, report=evidence/f"adapt-{tool}.log")
        if not rc:
            rc = run(tools/"compare-payloads.py", "--require-nonempty", point/"source/pilot-expected.json", out, report=evidence/f"compare-{tool}.json")
        statuses[tool] = rc
    print(key, statuses)
    (evidence/"status.json").write_text(json.dumps(statuses)+"\n")
