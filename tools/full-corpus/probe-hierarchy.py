"""Read-only structural probe of the frozen corpus: key identifiers, issuers, publication points (offline)."""
import collections, json, sys, tarfile
from pathlib import PurePosixPath
from asn1crypto import cms, x509
arc, ta_tpl, out = sys.argv[1:4]
URI = {"ripe": "rsync://rpki.ripe.net/repository/", "apnic": "rsync://rpki.apnic.net/repository/",
       "apnic-member": "rsync://rpki.apnic.net/member_repository/"}
def uri_of(p):
    top, rest = p.split("/", 1)
    return URI[top] + rest
def ids(c):
    t = c["tbs_certificate"]; ski = aki = None; ca = False; sia = {}
    for e in t["extensions"]:
        o = e["extn_id"].dotted
        if o == "2.5.29.14": ski = e["extn_value"].parsed.native
        elif o == "2.5.29.35": aki = e["extn_value"].parsed["key_identifier"].native
        elif o == "2.5.29.19": ca = bool(e["extn_value"].parsed["ca"].native)
        elif o == "1.3.6.1.5.5.7.1.11":
            for v in e["extn_value"].parsed:
                sia.setdefault(v["access_method"].dotted, []).append(v["access_location"].native)
    return ski, aki, ca, sia, t["issuer"].dump() == t["subject"].dump()
certs, signed_aki, crl_aki = {}, {}, {}
with tarfile.open(arc, "r:gz") as t:
    for m in t:
        if not m.isfile(): continue
        p = m.name.removeprefix("./").removeprefix("original/"); s = PurePosixPath(p).suffix.lower(); d = t.extractfile(m).read()
        if s == ".cer":
            certs[p] = ids(x509.Certificate.load(d))
        elif s in (".roa", ".asa", ".mft"):
            ee = cms.ContentInfo.load(d)["content"]["certificates"][0].chosen
            signed_aki[p] = ids(ee)[1]
        elif s == ".crl":
            from asn1crypto import crl
            c = crl.CertificateList.load(d)
            a = [e["extn_value"].parsed["key_identifier"].native for e in c["tbs_cert_list"]["crl_extensions"] if e["extn_id"].dotted == "2.5.29.35"]
            crl_aki[p] = a[0] if a else None
tpl = x509.Certificate.load(open(ta_tpl, "rb").read()); tski, taki, tca, tsia, tself = ids(tpl)
ca_ski = collections.Counter(v[0] for v in certs.values() if v[2])
ca_ski[tski] += 1
tas = [p for p, v in certs.items() if v[2] and (v[1] is None or v[1] == v[0])]
noncas = [p for p, v in certs.items() if not v[2]]
cert_orphans = [p for p, v in certs.items() if v[1] is not None and v[1] != v[0] and v[1] not in ca_ski]
so = [p for p, a in signed_aki.items() if a not in ca_ski]
co = [p for p, a in crl_aki.items() if a not in ca_ski]
# publication point consistency: object directory == issuer CA's caRepository
repo_of = collections.defaultdict(set)
for p, v in certs.items():
    if v[2]:
        for r in v[3].get("1.3.6.1.5.5.7.48.5", []): repo_of[v[0]].add(r)
for r in tsia.get("1.3.6.1.5.5.7.48.5", []): repo_of[tski].add(r)
pp_bad = []
for p, a in list(signed_aki.items()) + list(crl_aki.items()):
    if a in repo_of and (uri_of(p).rsplit("/", 1)[0] + "/") not in repo_of[a]:
        pp_bad.append(p)
ext_hosts = collections.Counter()
for p, v in certs.items():
    if v[2]:
        for r in v[3].get("1.3.6.1.5.5.7.48.5", []):
            if not any(r.startswith(b) for b in URI.values()): ext_hosts[r.split("/")[2]] += 1
res = {"certificates": len(certs), "ca_certificates": sum(1 for v in certs.values() if v[2]), "non_ca_certificates": noncas,
       "distinct_ca_ski": len(ca_ski), "ca_ski_shared_by_multiple_certs": sum(1 for k, n in ca_ski.items() if n > 1),
       "trust_anchors_in_archive": [(p, certs[p][4]) for p in tas], "ripe_ta_template": {"self_issued": tself, "aki_equals_ski": taki in (None, tski),
       "sia": tsia}, "certificates_with_unresolved_issuer": len(cert_orphans), "signed_objects_unresolved_issuer": len(so),
       "signed_unresolved_by_type": collections.Counter(PurePosixPath(p).suffix for p in so), "crls_unresolved_issuer": len(co),
       "objects_outside_issuer_publication_point": len(pp_bad), "examples_outside_pp": pp_bad[:5], "examples_unresolved": so[:3],
       "ca_repositories_on_external_hosts": ext_hosts}
open(out, "w").write(json.dumps(res, indent=1, default=str) + "\n")
print(json.dumps(res, default=str)[:3000])