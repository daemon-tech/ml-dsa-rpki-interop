"""Read the frozen manifest only; list publication-point candidates before PQ results."""
import collections
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys

p = Path(sys.argv[1])
raw = p.read_bytes()
points = collections.defaultdict(collections.Counter)
seen = set()
for line in raw.decode("utf-8").splitlines():
    digest, filename = line.split("  ", 1)
    if not re.fullmatch(r"[a-f0-9]{64}", digest) or not filename.startswith("./"):
        raise ValueError(f"unrecognized checksum entry: {filename!r}")
    path = PurePosixPath(filename[2:])
    if path in seen or ".." in path.parts or path.is_absolute():
        raise ValueError(f"invalid or duplicate path: {path!s}")
    seen.add(path)
    points[path.parent][path.suffix.lower()] += 1
rows = [
    {"publication_point": str(path), "roas": n[".roa"],
     "aspas": n[".asa"] + n[".aspa"], "files": sum(n.values())}
    for path, n in points.items()
    if n[".roa"] and (n[".asa"] + n[".aspa"]) and n[".mft"] == 1 and n[".crl"] == 1
]
rows.sort(key=lambda row: (row["files"], row["publication_point"]))
print(json.dumps({"input_sha256": hashlib.sha256(raw).hexdigest(),
                  "file_count": len(seen), "publication_point_count": len(points),
                  "rule": "one manifest, one CRL, at least one ROA and ASPA; smallest file count then pathname",
                  "candidate_count": len(rows), "first_candidates": rows[:20],
                  "limitations": "path-level census only; verify certificate ancestry, manifest closure and RSA before selecting",
                  }, indent=2))

