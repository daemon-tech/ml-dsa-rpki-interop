"""Verify the frozen RIPE NCC + APNIC corpus archive against its saved hashes (read-only, offline).

usage: verify-corpus.py ARCHIVE.tar.gz ARCHIVE.sha256 DATASET-MANIFEST.sha256 OUT.json
Checks: archive SHA-256 equals the saved value; every regular file in the archive has exactly
the SHA-256 listed in the dataset manifest; no file missing, none extra.
"""
import collections, hashlib, json, sys, tarfile
from pathlib import PurePosixPath
arc, arc_sum, manifest, out = sys.argv[1:5]
h = hashlib.sha256()
with open(arc, "rb") as f:
    for chunk in iter(lambda: f.read(1 << 20), b""):
        h.update(chunk)
saved = open(arc_sum, encoding="utf-8").read().split()[0].lower()
want = {}
for line in open(manifest, encoding="utf-8"):
    if line.strip():
        digest, path = line.rstrip("\n").split("  ", 1)
        want[path.removeprefix("./")] = digest
got, kinds, bytes_by = {}, collections.Counter(), collections.Counter()
with tarfile.open(arc, "r:gz") as t:
    for m in t:
        if not m.isfile():
            continue
        p = m.name.removeprefix("./").removeprefix("original/")  # archive root folder is original/
        data = t.extractfile(m).read()
        got[p] = hashlib.sha256(data).hexdigest()
        key = (PurePosixPath(p).parts[0], PurePosixPath(p).suffix.lower())
        kinds[key] += 1; bytes_by[key] += len(data)
mismatch = sorted(p for p in got if p in want and got[p] != want[p])
missing = sorted(set(want) - set(got)); extra = sorted(set(got) - set(want))
res = {"archive": arc.rsplit("/", 1)[-1], "archive_sha256": h.hexdigest(), "saved_archive_sha256": saved,
       "archive_hash_ok": h.hexdigest() == saved, "manifest_entries": len(want), "archive_files": len(got),
       "hash_mismatches": len(mismatch), "missing_from_archive": len(missing), "extra_in_archive": len(extra),
       "examples": {"mismatch": mismatch[:5], "missing": missing[:5], "extra": extra[:5]},
       "files_by_dir_and_type": {f"{d}{s}": {"files": kinds[(d, s)], "bytes": bytes_by[(d, s)]} for d, s in sorted(kinds)},
       "total_bytes": sum(bytes_by.values())}
res["verified"] = res["archive_hash_ok"] and not (mismatch or missing or extra)
open(out, "w").write(json.dumps(res, indent=1) + "\n")
print(json.dumps({k: res[k] for k in ("archive_hash_ok", "manifest_entries", "archive_files", "hash_mismatches", "missing_from_archive", "extra_in_archive", "total_bytes", "verified")}))
sys.exit(0 if res["verified"] else 1)