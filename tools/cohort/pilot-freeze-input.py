"""Materialize only hash-locked source objects and independently read expected payloads."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys
import tarfile
from asn1crypto import cms, x509, crl, core
from manifest_regen import Manifest
from rpki_payloads import parse_roa

class Providers(core.SequenceOf):
    _child_spec = core.Integer

class Aspa(core.Sequence):
    _fields = [('version',core.Integer,{'explicit':0,'default':0}),('customer',core.Integer),('providers',Providers)]

record = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8-sig"))
chosen, = (r for r in record["outcomes"] if r["status"] == "first structurally eligible")
needed = chosen["source_sha256"]
out = Path(sys.argv[3])
out.mkdir()
data = {}
with tarfile.open(sys.argv[1],"r|gz") as a:
    for m in a:
        if m.name.startswith("original/") and m.isfile() and m.name[9:] in needed:
            short = m.name[9:]
            b = a.extractfile(m).read()
            assert hashlib.sha256(b).hexdigest() == needed[short], short
            data[short] = b
assert set(data) == set(needed)
lo, hi = [], []
vrps, aspas, root = [], [], None
def dates(cert):
    val=cert["tbs_certificate"]["validity"]
    lo.append(val["not_before"].native)
    hi.append(val["not_after"].native)
for name, b in data.items():
    p = PurePosixPath(name)
    assert not p.is_absolute() and ".." not in p.parts
    dst=out/name
    dst.parent.mkdir(exist_ok=True,parents=True)
    dst.write_bytes(b)
    ext = p.suffix.lower()
    if ext == ".cer":
        cert = x509.Certificate.load(b, strict=True)
        dates(cert)
        if name == chosen["chain"][-1]["certificate"]:
            root={"source_self_issued":cert.subject==cert.issuer,"has_aia":bool(cert.authority_information_access_value)}
    elif ext == ".crl":
        obj=crl.CertificateList.load(b,strict=True)["tbs_cert_list"]
        lo.append(obj["this_update"].native)
        hi.append(obj["next_update"].native)
    else:
        sd=cms.ContentInfo.load(b,strict=True)["content"]
        dates(sd["certificates"][0].chosen)
        value=sd["encap_content_info"]["content"].contents
        if ext == ".mft":
            obj=Manifest.load(value,strict=True)
            lo.append(obj["this_update"].native)
            hi.append(obj["next_update"].native)
        elif ext == ".roa":
            vrps.extend(dict(asn=a,prefix=p,max_length=l) for a,p,l in sorted(parse_roa(value)))
        elif ext in {".asa",".aspa"}:
            obj=Aspa.load(value,strict=True)
            assert obj["version"].native == 1
            aspas.append(dict(customer_asn=obj["customer"].native,providers=[a.native for a in obj["providers"]]))
assert root and vrps and aspas
expected={"schema":1,"vrps":vrps,"aspas":aspas}
(out/"pilot-expected.json").write_text(json.dumps(expected,indent=2)+"\n")
print(json.dumps({"files":len(data),"root":root,"vrps":len(vrps),"aspas":len(aspas),
                  "time_intersection_start":max(lo).isoformat(),"time_intersection_end":min(hi).isoformat(),
                  "nonempty_time_intersection":max(lo)<min(hi)},indent=2))

