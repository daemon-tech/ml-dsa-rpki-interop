"""Repository size of a tree: object bytes per type, and RRDP snapshot.xml raw and gzip -6.

usage: measure-sizes.py TREE(.tar|.tar.gz) LABEL OUT.json
Same method as the earlier report (pipeline/rrdp_size.py): per source (ripe, apnic, apnic-member) one
snapshot.xml with <publish uri=...>base64</publish> records in sorted path order, gzip level 6
streamed. Only the 176,111 snapshot paths count (lab TALs and the external RIPE TA template are
excluded). Per-type gzip uses one separate level-6 stream per object type over the same records.
"""
import base64, collections, json, sys, tarfile, zlib
from pathlib import PurePosixPath
URI = {"ripe": "rsync://rpki.ripe.net/repository/", "apnic": "rsync://rpki.apnic.net/repository/",
       "apnic-member": "rsync://rpki.apnic.net/member_repository/"}
src, label, out = sys.argv[1:4]
objs = {}
with tarfile.open(src) as t:
    for m in t:
        if m.isfile():
            p = m.name.removeprefix("./").removeprefix("original/")
            if p.split("/", 1)[0] in URI:
                objs[p] = t.extractfile(m).read()
HEAD = ('<snapshot xmlns="http://www.ripe.net/rpki/rrdp" version="1" '
        'session_id="00000000-0000-4000-8000-000000000000" serial="1">\n').encode()
TAIL = b"</snapshot>\n"
res = {"label": label, "files": len(objs), "sources": {}, "by_type": {}}
typ = collections.defaultdict(lambda: {"files": 0, "object_bytes": 0, "publish_xml_bytes": 0})
tcomp = collections.defaultdict(lambda: zlib.compressobj(6, zlib.DEFLATED, 31)); tgz = collections.Counter()
for s, base in URI.items():
    comp = zlib.compressobj(6, zlib.DEFLATED, 31); raw = len(HEAD) + len(TAIL); gz = len(comp.compress(HEAD)); n = ob = 0
    for p in sorted((p for p in objs if p.split("/", 1)[0] == s), key=lambda p: PurePosixPath(p).parts):
        data = objs[p]; rel = p.split("/", 1)[1]; k = PurePosixPath(p).suffix.lower().lstrip(".")
        rec = b'<publish uri="' + (base + rel).encode() + b'">' + base64.b64encode(data) + b"</publish>\n"
        raw += len(rec); gz += len(comp.compress(rec)); n += 1; ob += len(data)
        typ[k]["files"] += 1; typ[k]["object_bytes"] += len(data); typ[k]["publish_xml_bytes"] += len(rec)
        tgz[k] += len(tcomp[k].compress(rec))
    gz += len(comp.compress(TAIL)) + len(comp.flush())
    res["sources"][s] = {"files": n, "object_bytes": ob, "snapshot_xml_bytes": raw, "snapshot_gzip6_bytes": gz}
for k in typ:
    tgz[k] += len(tcomp[k].flush()); typ[k]["publish_xml_gzip6_bytes"] = tgz[k]
res["by_type"] = dict(sorted(typ.items()))
res["total"] = {k: sum(v[k] for v in res["sources"].values()) for k in ("files", "object_bytes", "snapshot_xml_bytes", "snapshot_gzip6_bytes")}
open(out, "w").write(json.dumps(res, indent=1) + "\n")
print(label, json.dumps(res["total"]))