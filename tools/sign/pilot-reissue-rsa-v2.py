"""Reissue the locked four-CA pilot in a local RSA-only tree; never publish this tree."""
import base64
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys
import textwrap
from asn1crypto import cms, core, keys, x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from manifest_regen import FileAndHash, Manifest, manifest_econtent, manifest_hashes_match
import tbs_order as T

src = Path(sys.argv[1])
chosen, = (r for r in json.loads(Path(sys.argv[2]).read_text(encoding="utf-8-sig"))["outcomes"]
           if r["status"]=="first structurally eligible")
out = Path(sys.argv[3])
root = out / "repository"
root.mkdir(parents=True)
base = "rsync://example.invalid:8873/repository/"
chain = chosen["chain"][::-1]
leaf_paths = [p for p in chosen["source_sha256"]
              if str(PurePosixPath(p).parent) == chosen["publication_point"]
              and PurePosixPath(p).suffix.lower() in {".roa",".asa",".aspa"}]
def checked(p):
    data = (src/p).read_bytes()
    if hashlib.sha256(data).hexdigest() != chosen["source_sha256"][p]:
        raise ValueError(f"source hash mismatch: {p}")
    return data

def name(p):
    return PurePosixPath(p).name

def key():
    k = rsa.generate_private_key(public_exponent=65537,key_size=2048)
    pub = k.public_key().public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo)
    return k, pub, T.ski_of_spki(keys.PublicKeyInfo.load(pub))

def sign(k, value):
    return k.sign(value,padding.PKCS1v15(),hashes.SHA256())

def rewrite(cert, *, sia, aia, crldp):
    t = cert["tbs_certificate"]
    result = []
    for ext in t["extensions"]:
        oid = ext["extn_id"].dotted
        values = ext["extn_value"].parsed if oid in {"1.3.6.1.5.5.7.1.11","1.3.6.1.5.5.7.1.1","2.5.29.31"} else None
        if oid == "1.3.6.1.5.5.7.1.11":
            seen = set()
            vals=[]
            for v in values:
                method=v["access_method"].dotted
                if method in sia:
                    seen.add(method)
                    v["access_location"]=x509.GeneralName("uniform_resource_identifier",sia[method])
                    vals.append(v)
            if seen != set(sia):
                raise ValueError("SIA does not match expected object kind")
            ext["extn_value"]=x509.SubjectInfoAccessSyntax(vals)
        elif oid == "1.3.6.1.5.5.7.1.1":
            if aia is None:
                continue
            hits=[v for v in values if v["access_method"].dotted=="1.3.6.1.5.5.7.48.2"]
            if len(hits)!=1:
                raise ValueError("unexpected AIA")
            hits[0]["access_location"]=x509.GeneralName("uniform_resource_identifier",aia)
            ext["extn_value"]=x509.AuthorityInfoAccessSyntax(hits)
        elif oid == "2.5.29.31":
            if crldp is None:
                continue
            if len(values)!=1:
                raise ValueError("unexpected CRL DP")
            values[0]["distribution_point"]=x509.DistributionPointName(
                name="full_name",value=[x509.GeneralName("uniform_resource_identifier",crldp)])
            ext["extn_value"]=values
        result.append(ext)
    t["extensions"]=x509.Extensions(result)
    return cert

def cert_rel(i):
    return "ca.cer" if i==0 else f"l{i-1}/"+name(chain[i]["certificate"])

ca = [key() for _ in chain]
omit=0
for i, row in enumerate(chain):
    directory=root/f"l{i}"
    directory.mkdir()
    issuer_i=max(i-1,0)
    issuer=ca[issuer_i]
    orig=x509.Certificate.load(checked(row["certificate"]),strict=True)
    patched=rewrite(orig,sia={"1.3.6.1.5.5.7.48.5":base+f"l{i}/",
                              "1.3.6.1.5.5.7.48.10":base+f"l{i}/"+name(row["manifest"])},
                    aia=(base+cert_rel(issuer_i) if i else None),
                    crldp=(base+f"l{i-1}/"+name(chain[i-1]["crl"]) if i else None))
    if i == 0:
        # v2 fixture fix: the lab trust anchor must be self-issued (issuer == subject), otherwise
        # rpki-client classifies it as a non-TA CA (EXFLAG_SS unset). No-op when the source CA is already self-issued.
        patched["tbs_certificate"]["issuer"] = x509.Name.load(patched["tbs_certificate"]["subject"].dump())
    result=T.resign_certificate(patched.dump(force=True),ca[i][1], T.OID_SHA256_RSA,
                                lambda v:sign(issuer[0],v),issuer[2])
    if not T.verify_output_rsa(result.der,issuer[0].public_key()):
        raise ValueError("reissued certificate signature self-check failed")
    (root/cert_rel(i)).write_bytes(result.der)
    rev=T.resign_crl(checked(row["crl"]),T.OID_SHA256_RSA,lambda v:sign(ca[i][0],v),ca[i][2])
    (directory/name(row["crl"])).write_bytes(rev.der)
(out/"test.tal").write_text(base+"ca.cer\n\n"+textwrap.fill(base64.b64encode(ca[0][1]).decode(),64)+"\n")

def cms_out(path, i, replacement=None):
    original=checked(path)
    ci=cms.ContentInfo.load(original,strict=True)
    sd=ci["content"]
    e=sd["certificates"][0].chosen
    e=rewrite(e,sia={"1.3.6.1.5.5.7.48.11":base+f"l{i}/"+name(path)},
              aia=base+cert_rel(i),crldp=base+f"l{i}/"+name(chain[i]["crl"]))
    sd["certificates"][0]=cms.CertificateChoices({"certificate":e})
    priv,spki,_=key()
    result=T.resign_cms(ci.dump(force=True),T.OID_SHA256_RSA,lambda v:sign(priv,v),spki,
                        lambda v:sign(ca[i][0],v),ca[i][2],replacement)
    if T.verify_output_cms(result.der,priv.public_key(),"rsa") != (True,True):
        raise ValueError("reissued CMS self-check failed")
    if replacement is None and T.get_cms_econtent(result.der)!=T.get_cms_econtent(original):
        raise ValueError("source payload unexpectedly changed")
    (root/f"l{i}"/name(path)).write_bytes(result.der)
    return result.der

for path in leaf_paths:
    cms_out(path,len(chain)-1)
for i,row in enumerate(chain):
    directory=root/f"l{i}"
    manifest=Manifest.load(manifest_econtent(checked(row["manifest"])),strict=True)
    keep={p.name for p in directory.iterdir()}
    entries=[]
    for entry in manifest["file_list"]:
        n=entry["file"].native
        if n not in keep:
            omit+=1
            continue
        entry["hash"]=core.BitString(tuple((b >> (7-j)) & 1 for b in hashlib.sha256((directory/n).read_bytes()).digest() for j in range(8)))
        entries.append(entry)
    if {entry["file"].native for entry in entries}!=keep:
        raise ValueError("pilot output contains unlisted objects")
    manifest["file_list"]=entries
    der=cms_out(row["manifest"],i,manifest.dump(force=True))
    ok,bad,missing=manifest_hashes_match(der,directory)
    if bad or missing or ok!=len(entries):
        raise ValueError("local manifest self-check failed")
print(json.dumps({"algorithm":"RSA-2048","CAs":len(chain),"selected_source_objects":len(chosen["source_sha256"]),
                  "pruned_manifest_entries":omit,"preserves_roa_aspa_econtent":True,"production_trust_anchor_used":False}))

