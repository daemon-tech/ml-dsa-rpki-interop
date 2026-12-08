"""Re-sign the whole frozen RIPE NCC + APNIC corpus as one hierarchy under RSA-2048 or pure ML-DSA-65.

usage: reissue-full.py ARCHIVE.tar.gz DATASET-MANIFEST.sha256 RIPE-TA-TEMPLATE.cer OUTDIR rsa|mldsa65 WORKERS

Signer logic is the cohort v2 signer logic (tools/sign/pilot-reissue-*-v2.py) applied to every
object: fresh study key per CA key identifier and per EE certificate, TBS rebuilt before signing,
AKI/SKI rewritten, original ROA/ASPA eContent, validity and resources kept, manifests rebuilt with
SHA-256 file hashes, trust anchors self-issued (v2 rule). ML-DSA-65: RFC 9881/9882 OID
2.16.840.1.101.3.4.3.18 with absent parameters, CMS digest SHA-512. RSA: sha256WithRSAEncryption,
CMS digest SHA-256. Publication URIs are kept byte for byte (the tree is only served offline).
Objects whose issuer certificate is not in the snapshot are signed under a placeholder study key
and recorded as unreachable. Study keys exist only in memory. Never publish this tree.
Outputs: OUTDIR/tree.tar, OUTDIR/ledger.jsonl, OUTDIR/summary.json.
"""
import base64, collections, hashlib, io, json, multiprocessing as mp, sys, tarfile, textwrap, time
from pathlib import PurePosixPath
from asn1crypto import algos, cms, core, crl as acrl, keys, x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from manifest_regen import FileAndHash, Manifest, manifest_econtent
import tbs_order as T

ARC, MANIFEST, TA_TPL, OUT, MODE, WORKERS = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], int(sys.argv[6])
assert MODE in ("rsa", "mldsa65")
ALG = "ML-DSA-65"; PQ_OID = "2.16.840.1.101.3.4.3.18"; SHA512 = "2.16.840.1.101.3.4.2.3"
if MODE == "mldsa65":
    T.PQ_OIDS[ALG] = PQ_OID
    T.register_pq_oids()
OID = PQ_OID if MODE == "mldsa65" else T.OID_SHA256_RSA
RIPE_TA = "ta/ripe-ncc-ta.cer"   # rsync://rpki.ripe.net/ta/ripe-ncc-ta.cer
TALS = {"ripe": ("rsync://rpki.ripe.net/ta/ripe-ncc-ta.cer", RIPE_TA),
        "apnic": ("rsync://rpki.apnic.net/repository/apnic-rpki-root-iana-origin.cer", "apnic/apnic-rpki-root-iana-origin.cer")}

def log(**kw):
    kw["t"] = round(time.time() - START, 1); print(json.dumps(kw), file=sys.stderr, flush=True)

# ---------------- keys (in memory only) ----------------
def new_key(_=None):
    if MODE == "rsa":
        k = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        priv = k.private_bytes(serialization.Encoding.DER, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
        pub = k.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
        return priv, pub
    import oqs
    s = oqs.Signature(ALG); pk = s.generate_keypair()
    return s.export_secret_key(), T.pq_spki_der(ALG, pk)

class Key:
    def __init__(self, priv, spki):
        self.spki = spki; self.ski = T.ski_of_spki(keys.PublicKeyInfo.load(spki))
        if MODE == "rsa":
            self.k = serialization.load_der_private_key(priv, None); self.pub = self.k.public_key()
        else:
            import oqs
            self.k = oqs.Signature(ALG, secret_key=priv); self.pub = T.pq_spki_public_key(spki)[1]
    def sign(self, data):
        return self.k.sign(data, padding.PKCS1v15(), hashes.SHA256()) if MODE == "rsa" else self.k.sign(data)

KEYS = {}      # original key identifier -> (priv, spki) ; filled before workers fork
_cache = {}
def key_for(orig_id):
    k = _cache.get(orig_id)
    if k is None:
        k = _cache[orig_id] = Key(*KEYS[orig_id])
    return k

# ---------------- parsing ----------------
def cert_ids(c):
    ski = aki = None; ca = False
    for e in c["tbs_certificate"]["extensions"]:
        o = e["extn_id"].dotted
        if o == "2.5.29.14": ski = e["extn_value"].parsed.native
        elif o == "2.5.29.35": aki = e["extn_value"].parsed["key_identifier"].native
        elif o == "2.5.29.19": ca = bool(e["extn_value"].parsed["ca"].native)
    return ski, aki, ca

def issuer_of_signed(der):
    return cert_ids(cms.ContentInfo.load(der)["content"]["certificates"][0].chosen)[1]

def issuer_of_crl(der):
    c = acrl.CertificateList.load(der)
    for e in c["tbs_cert_list"]["crl_extensions"]:
        if e["extn_id"].dotted == "2.5.29.35":
            return e["extn_value"].parsed["key_identifier"].native
    return None

# ---------------- signing (v2 logic) ----------------
def require_alg(alg, oid):
    if alg["algorithm"].dotted != oid or not isinstance(alg["parameters"], core.Void):
        raise ValueError(f"wrong algorithm or non-absent parameters: {oid}")

def verify_cert(der, issuer):
    ok = T.verify_output_rsa(der, issuer.pub) if MODE == "rsa" else T.verify_output_cert_pq(der, ALG, issuer.pub)
    if not ok:
        raise ValueError("certificate signature self-check failed")

def resign_cms_any(der, ca, replacement=None):
    ee = Key(*new_key())
    if MODE == "rsa":
        r = T.resign_cms(der, T.OID_SHA256_RSA, ee.sign, ee.spki, ca.sign, ca.ski, replacement)
        if T.verify_output_cms(r.der, ee.pub, "rsa") != (True, True):
            raise ValueError("CMS self-check failed")
        verify_cert(T.get_cms_ee_cert(r.der), ca)
        return r.der
    ci = cms.ContentInfo.load(der); sd = ci["content"]
    issued = T.resign_certificate(sd["certificates"][0].chosen.dump(force=True), ee.spki, PQ_OID, ca.sign, ca.ski)
    ee_cert = x509.Certificate.load(issued.der, strict=True)
    require_alg(ee_cert["signature_algorithm"], PQ_OID)
    require_alg(ee_cert["tbs_certificate"]["subject_public_key_info"]["algorithm"], PQ_OID)
    verify_cert(issued.der, ca)
    sd["certificates"][0] = cms.CertificateChoices({"certificate": ee_cert})
    encap = sd["encap_content_info"]
    if replacement is not None:
        encap["content"] = replacement
    if len(sd["signer_infos"]) != 1:
        raise ValueError("unexpected number of signers")
    signer = sd["signer_infos"][0]
    dalg = lambda: algos.DigestAlgorithm({"algorithm": SHA512, "parameters": None})
    signer["digest_algorithm"] = dalg(); sd["digest_algorithms"] = [dalg()]
    if signer["sid"].name != "subject_key_identifier":
        raise ValueError("expected SKI signer identifier")
    signer["sid"] = cms.SignerIdentifier({"subject_key_identifier": ee_cert.key_identifier})
    signer["signature_algorithm"] = algos.SignedDigestAlgorithm({"algorithm": PQ_OID})
    T._set_message_digest(signer["signed_attrs"], hashlib.sha512(T._econtent_octets(encap)).digest())
    signer["signature"] = ee.sign(T.cms_signed_attrs_bytes(signer))
    out = ci.dump(force=True)
    sg = cms.ContentInfo.load(out, strict=True)["content"]
    rp = sg; sg = rp["signer_infos"][0]
    require_alg(sg["digest_algorithm"], SHA512); require_alg(rp["digest_algorithms"][0], SHA512); require_alg(sg["signature_algorithm"], PQ_OID)
    md = [a["values"][0].native for a in sg["signed_attrs"] if a["type"].native == "message_digest"]
    if md != [hashlib.sha512(T._econtent_octets(rp["encap_content_info"])).digest()]:
        raise ValueError("CMS digest self-check failed")
    if not T.verify_pq(ALG, ee.pub, T.cms_signed_attrs_bytes(sg), sg["signature"].native):
        raise ValueError("CMS signature self-check failed")
    return out

def verify_crl(der, issuer):
    c = acrl.CertificateList.load(der); tbs = c["tbs_cert_list"].dump(); sig = c["signature"].native
    if MODE == "rsa":
        issuer.pub.verify(sig, tbs, padding.PKCS1v15(), hashes.SHA256())
    elif not T.verify_pq(ALG, issuer.pub, tbs, sig):
        raise ValueError("CRL signature self-check failed")

def do_object(path):
    """Certificates, CRLs, ROAs and ASPAs. Returns (path, new_der, info)."""
    der = ORIG[path]; kind = PurePosixPath(path).suffix.lower(); info = {}
    if kind == ".cer":
        c = x509.Certificate.load(der); ski, aki, ca = cert_ids(c)
        if ca:
            ta = aki is None or aki == ski
            own = key_for(ski); issuer = own if ta else key_for(aki)
            if ta and c["tbs_certificate"]["issuer"].dump() != c["tbs_certificate"]["subject"].dump():
                c["tbs_certificate"]["issuer"] = x509.Name.load(c["tbs_certificate"]["subject"].dump())
                der = c.dump(force=True); info["self_issued_fix"] = True
            new = T.resign_certificate(der, own.spki, OID, issuer.sign, issuer.ski).der
            info["role"] = "trust_anchor" if ta else "ca"
        else:   # BGPsec router certificate: subject key is the router's key and is kept
            issuer = key_for(aki)
            spki = c["tbs_certificate"]["subject_public_key_info"].dump()
            new = T.resign_certificate(der, spki, OID, issuer.sign, issuer.ski, update_ski=False).der
            info["role"] = "router_certificate"
        verify_cert(new, issuer)
    elif kind == ".crl":
        issuer = key_for(issuer_of_crl(der))
        new = T.resign_crl(der, OID, issuer.sign, issuer.ski).der
        verify_crl(new, issuer); info["role"] = "crl"
    elif kind in (".roa", ".asa"):
        new = resign_cms_any(der, key_for(issuer_of_signed(der)))
        if T.get_cms_econtent(new) != T.get_cms_econtent(der):
            raise ValueError("payload eContent changed")
        info["role"] = kind[1:]
    else:
        raise ValueError(f"unexpected object type {path}")
    return path, new, info

def bits(digest):
    return core.BitString(tuple((b >> (7 - j)) & 1 for b in digest for j in range(8)))

def do_manifest(path):
    der = ORIG[path]; d = str(PurePosixPath(path).parent)
    m = Manifest.load(manifest_econtent(der), strict=True)
    st = collections.Counter(); entries = []
    for e in m["file_list"]:
        name = e["file"].native; p = f"{d}/{name}"; old = e["hash"].contents[1:]
        if p not in NEWHASH:
            st["kept_missing_file"] += 1
        elif p in ORIGHASH and bytes.fromhex(ORIGHASH[p]) != old:
            st["kept_original_mismatch"] += 1
        else:
            e["hash"] = bits(bytes.fromhex(NEWHASH[p])); st["updated"] += 1
        entries.append(e)
    m["file_list"] = entries
    new = resign_cms_any(der, key_for(issuer_of_signed(der)), m.dump(force=True))
    return path, new, {"role": "mft", **st}

# ---------------- main ----------------
def main():
    global ORIG, ORIGHASH, NEWHASH, START
    START = time.time()
    want = {}
    for line in open(MANIFEST, encoding="utf-8"):
        if line.strip():
            h, p = line.rstrip("\n").split("  ", 1); want[p.removeprefix("./")] = h
    ORIG, ORIGHASH = {}, {}
    with tarfile.open(ARC, "r:gz") as t:
        for m in t:
            if m.isfile():
                p = m.name.removeprefix("./").removeprefix("original/"); d = t.extractfile(m).read()
                h = hashlib.sha256(d).hexdigest()
                if want.get(p) != h:
                    raise SystemExit(f"source hash mismatch: {p}")
                ORIG[p] = d; ORIGHASH[p] = h
    if len(ORIG) != len(want):
        raise SystemExit("source count mismatch")
    tpl = open(TA_TPL, "rb").read(); ORIG[RIPE_TA] = tpl
    log(phase="loaded", source_files=len(want), template=RIPE_TA)
    # key identifiers
    ca_ids, signer_ids = set(), {}
    for p, d in ORIG.items():
        k = PurePosixPath(p).suffix.lower()
        if k == ".cer":
            ski, aki, ca = cert_ids(x509.Certificate.load(d))
            if ca: ca_ids.add(ski)
            if aki is not None and aki != ski: signer_ids[p] = aki
        elif k == ".crl": signer_ids[p] = issuer_of_crl(d)
        else: signer_ids[p] = issuer_of_signed(d)
    unresolved = {p: a for p, a in signer_ids.items() if a not in ca_ids}
    placeholder_ids = set(unresolved.values())
    need = sorted(ca_ids | placeholder_ids)
    with mp.Pool(WORKERS) as pool:
        for kid, kv in zip(need, pool.imap(new_key, need, chunksize=64)):
            KEYS[kid] = kv
    log(phase="ca_keys", ca_key_ids=len(ca_ids), placeholder_key_ids=len(placeholder_ids), unresolved_objects=len(unresolved))
    NEWHASH = {}; ledger = open(f"{OUT}/ledger.jsonl", "w"); tf = tarfile.open(f"{OUT}/tree.tar", "w", format=tarfile.PAX_FORMAT)
    def emit(path, der, info):
        ti = tarfile.TarInfo(path); ti.size = len(der); ti.mtime = 0; ti.mode = 0o644
        tf.addfile(ti, io.BytesIO(der)); h = hashlib.sha256(der).hexdigest(); NEWHASH[path] = h
        status = "reissued_unreachable_placeholder_issuer" if path in unresolved else "reissued"
        ledger.write(json.dumps({"path": path, "status": status, "orig_sha256": ORIGHASH.get(path, hashlib.sha256(ORIG[path]).hexdigest()),
                                 "new_sha256": h, "orig_bytes": len(ORIG[path]), "new_bytes": len(der), **info}) + "\n")
    ordinary = sorted(p for p in ORIG if not p.lower().endswith(".mft"))
    mfts = sorted(p for p in ORIG if p.lower().endswith(".mft"))
    with mp.Pool(WORKERS) as pool:
        for i, r in enumerate(pool.imap_unordered(do_object, ordinary, chunksize=64), 1):
            emit(*r)
            if i % 10000 == 0: log(phase="ordinary", done=i, of=len(ordinary))
    log(phase="ordinary_done", objects=len(ordinary))
    with mp.Pool(WORKERS) as pool:       # forked after NEWHASH is complete
        for i, r in enumerate(pool.imap_unordered(do_manifest, mfts, chunksize=32), 1):
            emit(*r)
            if i % 5000 == 0: log(phase="manifest", done=i, of=len(mfts))
    tals = {}
    for name, (uri, path) in TALS.items():
        ta = x509.Certificate.load(ORIG[path]); spki = KEYS[cert_ids(ta)[0]][1]
        txt = (uri + "\n\n" + textwrap.fill(base64.b64encode(spki).decode(), 64) + "\n").encode()
        ti = tarfile.TarInfo(f"tals/{name}.tal"); ti.size = len(txt); ti.mtime = 0; ti.mode = 0o644; tf.addfile(ti, io.BytesIO(txt))
        tals[name] = uri
    tf.close(); ledger.close()
    summary = {"mode": MODE, "algorithm": "ML-DSA-65" if MODE == "mldsa65" else "RSA-2048", "signature_oid": OID,
               "cms_digest": "SHA-512" if MODE == "mldsa65" else "SHA-256", "manifest_file_hash": "SHA-256",
               "source_files": len(want), "extra_trust_anchor_template": RIPE_TA, "objects_written": len(NEWHASH),
               "ca_key_ids": len(ca_ids), "placeholder_key_ids": len(placeholder_ids),
               "objects_with_issuer_not_in_snapshot": len(unresolved),
               "unreachable_by_type": dict(collections.Counter(PurePosixPath(p).suffix for p in unresolved)),
               "tals": tals, "uris": "unchanged", "keys_written_to_disk": False, "seconds": round(time.time() - START, 1)}
    json.dump(summary, open(f"{OUT}/summary.json", "w"), indent=1)
    log(phase="done", **{k: summary[k] for k in ("objects_written", "seconds")})

if __name__ == "__main__":
    main()