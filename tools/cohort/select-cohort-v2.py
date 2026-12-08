"""Compute and freeze a deterministic size-stratified pre-validation cohort."""
import hashlib
import json
from pathlib import Path

main = Path(__file__).with_name("pilot-prescreen.py")
# Reuse the exact pilot screen while requesting all ranked rows.
import runpy
from contextlib import redirect_stdout
from io import StringIO
with redirect_stdout(StringIO()):
    scope = runpy.run_path(str(main), run_name='__main__')
expected_digest = "ba1ed621f5df21022c0f0762ab98163acee8223d409f71bf82ccd55e58e25865"
if hashlib.sha256(scope["raw"]).hexdigest() != expected_digest:
    raise SystemExit("frozen manifest does not match the pilot")
pilot = "apnic-member/A9110C7C/29F7A0406EF711E69E32670AC4F9AE02"
rows = [r for r in scope["rows"] if r["publication_point"] != pilot]
if len(rows) + 1 != len(scope["rows"]):
    raise SystemExit("could not uniquely exclude pilot")
selected = []
strata = []
seen = set()
def key(row):
    return hashlib.sha256(("paper2-cohort-v1:" + row["publication_point"]).encode()).hexdigest()
for i, (low, high) in enumerate(((4, 4), (5, 5), (6, 15), (16, float('inf')))):
    candidates = [r for r in rows if low <= r['files'] <= high]
    strata.append({"id": i + 1, "count": len(candidates), "min_files": min((r["files"] for r in candidates), default=None), "max_files": max((r["files"] for r in candidates), default=None)})
    added = 0
    for row in sorted(candidates, key=lambda row: (key(row), row["publication_point"])):
        account = tuple(row["publication_point"].split("/")[:2])
        if account in seen:
            continue
        seen.add(account)
        selected.append({**row, "stratum": i + 1, "selection_digest": key(row)})
        added += 1
        if added == 2:
            break
    strata[-1]["selected"] = added
print(json.dumps({"input_sha256": expected_digest, "excluded_pilot": pilot,
                  "strata": strata, "first_candidates": selected}, indent=2))


