"""Stage 4 extractor: parse RPKI objects with asn1crypto (pure Python) and stream check records to
the AWS-LC verifier. No cryptographic decision is made here; no hash or signature is computed here.

usage: extract.py SOURCE TAL [TAL ...] | mldsa-awslc-verify failures.tsv
SOURCE is a repository directory or a tree tar. Paths inside the source are matched to the TAL
URIs by their trailing path. Issuer keys are found by AKI -> SKI; trust anchors by the TAL key.
"""
import base64, hashlib, os, struct, sys, tarfile
def _forbidden(*a, **k):
    raise RuntimeError("hashing in the extractor is forbidden; all digests are computed by the AWS-LC verifier")
for _n in ("md5", "sha1", "sha224", "sha256", "sha384", "sha512", "new", "blake2b", "blake2s"):
    setattr(hashlib, _n, _forbidden)
from pathlib import PurePosixPath
from asn1crypto import cms, core, crl as acrl, keys, x509

src, tals = sys.argv[1], sys.argv[2:]
out = sys.stdout.buffer
def rec(kind, obj, check, *fields):
    out.write(bytes([kind]))
    for f in (obj.encode(), check.encode()) + fields:
        out.write(struct.pack(">I", len(f))); out.write(f)

objs = {}
if os.path.isdir(src):
    for d, _, fs in os.walk(src):
        for n in fs:
            p = os.path.join(d, n); objs[os.path.relpath(p, src).replace(os.sep, "/")] = open(p, "rb").read()
else:
    with tarfile.open(src) as t:
        for m in t:
            if m.isfile(): objs[m.name] = t.extractfile(m).read()
EXT = (".cer", ".crl", ".mft", ".roa", ".asa")
objs = {p: d for p, d in objs.items() if PurePosixPath(p).suffix.lower() in EXT}

class AnySeq(core.SequenceOf):
    _child_spec = core.Any
def raw(x):
    """Original encoding of a parsed value (never re-serialized, so signed bytes stay exact)."""
    return x._header + x.contents + (x._trailer or b"")
def tbs_raw(x):
    return AnySeq.load(raw(x))[0].dump()

def spki_parts(spki):
    seq = AnySeq.load(raw(spki) if spki._header else spki.dump())          # generic parse: no algorithm-specific key decoding
    bits = seq[1].contents
    return seq[0].dump(), bits[1:] if bits else b""
def ski_aki(c):
    ski = aki = None
    for e in c["tbs_certificate"]["extensions"] or []:
        if e["extn_id"].dotted == "2.5.29.14": ski = e["extn_value"].parsed.native
        elif e["extn_id"].dotted == "2.5.29.35": aki = e["extn_value"].parsed["key_identifier"].native
    return ski, aki

# trust anchors from TALs
ta_key = {}
for t in tals:
    lines = [l.strip() for l in open(t) if l.strip()]
    uri = next(l for l in lines if l.startswith("rsync://") or l.startswith("https://"))
    b64 = "".join(l for l in lines if not (l.startswith("rsync://") or l.startswith("https://") or l.startswith("#")))
    spki = keys.PublicKeyInfo.load(base64.b64decode(b64))
    tail = uri.split("/")[-1]
    hits = [p for p in objs if p.endswith("/" + tail) or p == tail]
    for p in hits: ta_key[p] = spki_parts(spki)

# CA keys by SKI
ca = {}
certs = {}
for p, d in objs.items():
    if p.lower().endswith(".cer"):
        c = x509.Certificate.load(d); certs[p] = c; ski, aki = ski_aki(c)
        if ski is not None: ca.setdefault(ski, spki_parts(c["tbs_certificate"]["subject_public_key_info"]))

def check_cert(obj, tag, c, issuer):
    outer = raw(c["signature_algorithm"]); inner = raw(c["tbs_certificate"]["signature"])
    alg = outer if outer == inner else b"tbs-and-outer-algorithm-differ"
    if issuer is None:
        rec(4, obj, tag + ":issuer-key"); return
    rec(1, obj, tag + ":signature", alg, issuer[0], issuer[1], tbs_raw(c), c["signature_value"].native)

for p, d in sorted(objs.items()):
    s = PurePosixPath(p).suffix.lower()
    if s == ".cer":
        c = certs[p]; ski, aki = ski_aki(c)
        issuer = ta_key.get(p) if p in ta_key else ca.get(aki)
        check_cert(p, "certificate", c, issuer)
    elif s == ".crl":
        c = acrl.CertificateList.load(d); aki = None
        for e in c["tbs_cert_list"]["crl_extensions"] or []:
            if e["extn_id"].dotted == "2.5.29.35": aki = e["extn_value"].parsed["key_identifier"].native
        issuer = ca.get(aki)
        if issuer is None: rec(4, p, "crl:issuer-key"); continue
        outer = raw(c["signature_algorithm"]); inner = raw(c["tbs_cert_list"]["signature"])
        rec(1, p, "crl:signature", outer if outer == inner else b"tbs-and-outer-algorithm-differ", issuer[0], issuer[1],
            tbs_raw(c), c["signature"].native)
    else:
        ci = cms.ContentInfo.load(d); sd = ci["content"]; ee = sd["certificates"][0].chosen; _, aki = ski_aki(ee)
        check_cert(p, "ee-certificate", ee, ca.get(aki))
        si = sd["signer_infos"][0]
        econtent = sd["encap_content_info"]["content"].contents
        md = [a["values"][0].native for a in si["signed_attrs"] if a["type"].native == "message_digest"]
        rec(2, p, "cms:message-digest", raw(si["digest_algorithm"]), econtent, md[0] if md else b"")
        attrs = raw(si["signed_attrs"]); attrs = b"\x31" + attrs[1:]   # [0] IMPLICIT -> SET OF for signing
        eepk = spki_parts(ee["tbs_certificate"]["subject_public_key_info"])
        rec(1, p, "cms:signature", raw(si["signature_algorithm"]), eepk[0], eepk[1], attrs, si["signature"].native)
        if s == ".mft":
            from manifest_asn1 import Manifest
            m = Manifest.load(econtent); base = str(PurePosixPath(p).parent)
            for e in m["file_list"]:
                q = f"{base}/{e['file'].native}" if base != "." else e["file"].native
                if q in objs or os.path.isdir(src) and os.path.exists(os.path.join(src, q)):
                    data = objs.get(q) or open(os.path.join(src, q), "rb").read()
                    rec(3, p, "manifest:file-hash", data, e["hash"].contents[1:])
                else:
                    rec(4, p, "manifest:listed-file-present")
out.flush()
assert "cryptography" not in sys.modules and "oqs" not in sys.modules, "crypto library loaded"