"""Re-seal a frozen pure ML-DSA-65 lab tree with fresh study keys and apply exactly one mutation.

Why: a mutated object must still be listed with its correct hash on a correctly signed manifest;
otherwise the validator stops at the manifest hash check and the intended check is never reached.
Every CA, CRL, EE certificate, signed object and manifest is re-signed in-process; payloads, names,
URIs and validity windows are copied unchanged from the input tree. Lab use only; never publish.

usage: reseal-mutate.py INPUT_TREE OUTPUT_DIR [CASE ...]
Writes OUTPUT_DIR/<case>/{repository/,test.tal,mutation.json}. Without CASE arguments: the positive control and the six
ROA/CA/manifest mutations (a-f). The ASPA mutations (g-k) are selected by name.
"""
import base64, hashlib, json, sys, textwrap
from pathlib import Path, PurePosixPath
from asn1crypto import algos, cms, core, keys, x509
import tbs_order as T
from manifest_regen import Manifest, manifest_econtent, manifest_hashes_match

ALG, OID = "ML-DSA-65", "2.16.840.1.101.3.4.3.18"
OID44 = "2.16.840.1.101.3.4.3.17"
T.PQ_OIDS[ALG] = OID
T.PQ_OIDS["ML-DSA-44"] = OID44
T.register_pq_oids()
BASE = "rsync://example.invalid:8873/repository/"
SHA512 = "2.16.840.1.101.3.4.2.3"
CASES = ["positive", "a-roa-signature-byte", "b-ca-signature-byte", "c-oid-ml-dsa-44",
         "d-parameters-null", "e-econtent-byte", "f-manifest-hash-mismatch"]
# ASPA-specific mutations. g-i mirror a, e, c on the ASPA; j and k change the provider set and are validly re-signed,
# so only the ASPA profile checks (draft-ietf-sidrops-aspa-profile-32, Section 3.3) can reject them.
ASPA_CASES = ["g-aspa-signature-byte", "h-aspa-econtent-byte", "i-aspa-oid-ml-dsa-44",
              "j-aspa-duplicate-provider", "k-aspa-customer-in-providers"]
ASPA_AS_ROA = {"g-aspa-signature-byte": "a-roa-signature-byte", "h-aspa-econtent-byte": "e-econtent-byte",
               "i-aspa-oid-ml-dsa-44": "c-oid-ml-dsa-44"}


class ProviderASSet(core.SequenceOf):
    _child_spec = core.Integer


class ASProviderAttestation(core.Sequence):
    _fields = [("version", core.Integer, {"explicit": 0, "default": 0}), ("customer", core.Integer),
               ("providers", ProviderASSet)]


def aspa_bad_providers(econtent, kind):
    a = ASProviderAttestation.load(econtent, strict=True)
    if a.dump(force=True) != econtent:
        raise ValueError("ASPA eContent does not round-trip")
    before = [p.native for p in a["providers"]]
    after = before + [before[-1]] if kind == "j-aspa-duplicate-provider" else sorted(before + [a["customer"].native])
    a["providers"] = after
    out = a.dump(force=True)
    chk = ASProviderAttestation.load(out)
    return out, {"field": "ASPA eContent providers", "customer": a["customer"].native, "version": chk["version"].native,
                 "providers_before": before, "providers_after": [p.native for p in chk["providers"]], "resigned": True}
sha = lambda b: hashlib.sha256(b).hexdigest()


def new_key():
    k = T.OqsSigner(ALG)
    return k, k.spki_der, T.ski_of_spki(keys.PublicKeyInfo.load(k.spki_der))


def sia(cert):
    out = {}
    for ext in cert["tbs_certificate"]["extensions"]:
        if ext["extn_id"].dotted == "1.3.6.1.5.5.7.1.11":
            for v in ext["extn_value"].parsed:
                out[v["access_method"].dotted] = v["access_location"].native
    return out


def rel(uri):
    if not uri.startswith(BASE):
        raise ValueError(f"URI outside lab repository: {uri}")
    return uri[len(BASE):]


def resign_cms(der, ca_key, ca_ski, replacement=None):
    ci = cms.ContentInfo.load(der, strict=True)
    sd = ci["content"]
    ee_key, ee_spki, _ = new_key()
    ee_der = sd["certificates"][0].chosen.dump(force=True)
    issued = T.resign_certificate(ee_der, ee_spki, OID, ca_key.sign, ca_ski)
    if not T.verify_output_cert_pq(issued.der, ALG, ca_key.public_key):
        raise ValueError("EE self-check failed")
    sd["certificates"][0] = cms.CertificateChoices({"certificate": x509.Certificate.load(issued.der, strict=True)})
    encap = sd["encap_content_info"]
    if replacement is not None:
        encap["content"] = replacement
    signer, = sd["signer_infos"]
    dig = lambda: algos.DigestAlgorithm({"algorithm": SHA512, "parameters": None})
    signer["digest_algorithm"] = dig()
    sd["digest_algorithms"] = [dig()]
    signer["sid"] = cms.SignerIdentifier({"subject_key_identifier": x509.Certificate.load(issued.der).key_identifier})
    signer["signature_algorithm"] = algos.SignedDigestAlgorithm({"algorithm": OID})
    T._set_message_digest(signer["signed_attrs"], hashlib.sha512(T._econtent_octets(encap)).digest())
    signer["signature"] = ee_key.sign(T.cms_signed_attrs_bytes(signer))
    out = ci.dump(force=True)
    chk = cms_check(out)
    if not (chk["signature_valid"] and chk["digest_matches"] and chk["sig_alg_oid"] == OID and chk["params_absent"]):
        raise ValueError(f"CMS self-check failed {chk}")
    return out


def cms_check(der):
    sd = cms.ContentInfo.load(der)["content"]
    sg = sd["signer_infos"][0]
    ee = sd["certificates"][0].chosen
    _, pub = T.pq_spki_public_key(ee["tbs_certificate"]["subject_public_key_info"].dump())
    md = [a["values"][0].native for a in sg["signed_attrs"] if a["type"].native == "message_digest"][0]
    return {"signature_valid": T.verify_pq(ALG, pub, T.cms_signed_attrs_bytes(sg), sg["signature"].native),
            "digest_matches": md == hashlib.sha512(T._econtent_octets(sd["encap_content_info"])).digest(),
            "sig_alg_oid": sg["signature_algorithm"]["algorithm"].dotted,
            "params_absent": isinstance(sg["signature_algorithm"]["parameters"], core.Void),
            "econtent_sha256": sha(T._econtent_octets(sd["encap_content_info"])),
            "signed_attrs_sha256": sha(T.cms_signed_attrs_bytes(sg))}


def flip_middle(b):
    b = bytearray(b)
    i = len(b) // 2
    b[i] ^= 0x01
    return bytes(b), i


def mutate_roa(der, kind):
    ci = cms.ContentInfo.load(der, strict=True)
    sd = ci["content"]
    sg = sd["signer_infos"][0]
    note = {}
    if kind == "a-roa-signature-byte":
        sg["signature"], i = flip_middle(sg["signature"].native)
        note = {"field": "SignerInfo.signature", "byte_index": i, "xor": "0x01"}
    elif kind == "c-oid-ml-dsa-44":
        sg["signature_algorithm"] = algos.SignedDigestAlgorithm({"algorithm": OID44})
        note = {"field": "SignerInfo.signatureAlgorithm", "from": OID, "to": OID44, "resigned": False}
    elif kind == "d-parameters-null":
        sg["signature_algorithm"] = algos.SignedDigestAlgorithm({"algorithm": OID, "parameters": core.Null()})
        note = {"field": "SignerInfo.signatureAlgorithm.parameters", "from": "absent", "to": "NULL", "resigned": False}
    elif kind == "e-econtent-byte":
        enc = sd["encap_content_info"]
        octets = bytearray(T._econtent_octets(enc))
        octets[-1] ^= 0x01
        enc["content"] = core.ParsableOctetString(bytes(octets))
        note = {"field": "eContent (ROA payload)", "byte_index": len(octets) - 1, "xor": "0x01", "resigned": False}
    else:
        raise ValueError(kind)
    return ci.dump(force=True), note


class Builder:
    def __init__(self, src, out, case):
        self.src, self.out, self.case = src, out, case
        self.done = set()
        self.report = {"case": case, "algorithm": ALG}
        roas = sorted(p.relative_to(src / "repository").as_posix() for p in (src / "repository").rglob("*.roa"))
        if not roas:
            raise ValueError("no ROA")
        self.roa = roas[0]
        aspas = sorted(p.relative_to(src / "repository").as_posix() for p in (src / "repository").rglob("*.asa"))
        self.aspa = aspas[0] if aspas else None
        if case in ASPA_CASES and not self.aspa:
            raise ValueError("no ASPA")
        self.roa_dir = str(PurePosixPath(self.roa).parent)
        self.ca_for_roa = None  # filled while walking: the cert whose pub point holds the ROA

    def read(self, r):
        return (self.src / "repository" / r).read_bytes()

    def write(self, r, data):
        p = self.out / "repository" / r
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)

    def ca(self, cert_rel, issuer):
        orig = self.read(cert_rel)
        k, spki, ski = new_key()
        signer, aki = (k, ski) if issuer is None else issuer
        res = T.resign_certificate(orig, spki, OID, signer.sign, aki)
        if not T.verify_output_cert_pq(res.der, ALG, signer.public_key):
            raise ValueError("CA self-check failed")
        der = res.der
        info = sia(x509.Certificate.load(der))
        repo = rel(info["1.3.6.1.5.5.7.48.5"]).rstrip("/")
        mft = rel(info["1.3.6.1.5.5.7.48.10"])
        holds_roa = (repo or ".") == self.roa_dir
        if holds_roa:
            self.ca_for_roa = cert_rel
            if self.case == "b-ca-signature-byte":
                c = x509.Certificate.load(der)
                before = der
                c["signature_value"], i = flip_middle(c["signature_value"].native)
                der = c.dump(force=True)
                self.report["mutation"] = {"target": cert_rel, "field": "Certificate.signatureValue", "byte_index": i,
                                           "xor": "0x01", "sha256_before": sha(before), "sha256_after": sha(der),
                                           "signature_still_valid": T.verify_output_cert_pq(der, ALG, signer.public_key)}
        self.write(cert_rel, der)
        self.done.add(cert_rel)
        if issuer is None:
            self.ta = (k, spki)
        self.pubpoint(repo, mft, k, ski)

    def pubpoint(self, repo, mft_rel, k, ski):
        join = (lambda n: f"{repo}/{n}") if repo else (lambda n: n)
        orig_mft = self.read(mft_rel)
        manifest = Manifest.load(manifest_econtent(orig_mft), strict=True)
        names = [e["file"].native for e in manifest["file_list"]]
        for n in names:
            r = join(n)
            if r in self.done:
                continue
            suf = PurePosixPath(n).suffix.lower()
            if suf == ".cer":
                self.ca(r, (k, ski))
                continue
            if suf == ".crl":
                res = T.resign_crl(self.read(r), OID, k.sign, ski)
                if not T.verify_output_crl_pq(res.der, ALG, k.public_key):
                    raise ValueError("CRL self-check failed")
                der = res.der
            else:
                orig = self.read(r)
                if r == self.aspa and self.case in ("j-aspa-duplicate-provider", "k-aspa-customer-in-providers"):
                    econ, note = aspa_bad_providers(T.get_cms_econtent(orig), self.case)
                    der = resign_cms(orig, k, ski, econ)
                    note.update({"target": r, "check_after": cms_check(der)})
                    self.report["mutation"] = note
                else:
                    der = resign_cms(orig, k, ski)
                    if T.get_cms_econtent(der) != T.get_cms_econtent(orig):
                        raise ValueError("payload changed")
                if r == self.aspa and self.case in ASPA_AS_ROA:
                    before = cms_check(der)
                    der2, note = mutate_roa(der, ASPA_AS_ROA[self.case])
                    note["field"] = note["field"].replace("ROA payload", "ASPA payload")
                    after = cms_check(der2)
                    note.update({"target": r, "sha256_before": sha(der), "sha256_after": sha(der2),
                                 "check_before": before, "check_after": after})
                    self.report["mutation"] = note
                    der = der2
                if r == self.roa and self.case in ("a-roa-signature-byte", "c-oid-ml-dsa-44", "d-parameters-null", "e-econtent-byte"):
                    before = cms_check(der)
                    der2, note = mutate_roa(der, self.case)
                    after = cms_check(der2)
                    note.update({"target": r, "sha256_before": sha(der), "sha256_after": sha(der2),
                                 "check_before": before, "check_after": after})
                    self.report["mutation"] = note
                    der = der2
            self.write(r, der)
            self.done.add(r)
        out_dir = self.out / "repository" / repo if repo else self.out / "repository"
        present = {p.name for p in out_dir.iterdir() if p.is_file()} - {PurePosixPath(mft_rel).name}
        if repo == "" and "ca.cer" in present and "ca.cer" not in names:
            present.discard("ca.cer")
        if set(names) != present:
            raise ValueError(f"unlisted/missing files in {repo!r}: {sorted(set(names) ^ present)}")
        entries = []
        for e in manifest["file_list"]:
            n = e["file"].native
            digest = bytearray(hashlib.sha256((out_dir / n).read_bytes()).digest())
            if self.case == "f-manifest-hash-mismatch" and join(n) == self.roa:
                good = bytes(digest)
                digest[0] ^= 0x01
                self.report["mutation"] = {"target": mft_rel, "field": f"fileList entry {n}", "byte_index": 0,
                                           "xor": "0x01", "listed_hash": bytes(digest).hex(), "actual_hash": good.hex(),
                                           "manifest_resigned_correctly": True}
            e["hash"] = core.BitString(tuple((b >> (7 - j)) & 1 for b in digest for j in range(8)))
            entries.append(e)
        manifest["file_list"] = entries
        der = resign_cms(orig_mft, k, ski, manifest.dump(force=True))
        ok, bad, missing = manifest_hashes_match(der, out_dir)
        expect_bad = [PurePosixPath(self.roa).name] if (self.case == "f-manifest-hash-mismatch" and self.roa_dir == (repo or ".")) else []
        if missing or bad != expect_bad or ok != len(entries) - len(expect_bad):
            raise ValueError(f"manifest self-check unexpected: ok={ok} bad={bad} missing={missing}")
        self.report.setdefault("manifests", []).append({"manifest": mft_rel, "ok": ok, "bad": bad, "missing": missing})
        self.write(mft_rel, der)
        self.done.add(mft_rel)


def build(src, out, case):
    b = Builder(src, out, case)
    tal_lines = (src / "test.tal").read_text().splitlines()
    ta_uri = tal_lines[0].strip()
    b.ca(rel(ta_uri), None)
    (out / "test.tal").write_text(ta_uri + "\n\n" + textwrap.fill(base64.b64encode(b.ta[1]).decode(), 64) + "\n")
    if case != "positive" and "mutation" not in b.report:
        raise ValueError(f"mutation {case} not applied")
    b.report.update({"target_roa": b.roa, "target_aspa": b.aspa, "ca_holding_roa": b.ca_for_roa, "input_tree": str(src),
                     "files": {p.relative_to(out).as_posix(): sha(p.read_bytes()) for p in sorted(out.rglob("*")) if p.is_file()}})
    (out / "mutation.json").write_text(json.dumps(b.report, indent=2, default=str) + "\n")
    return b.report


if __name__ == "__main__":
    src, dest = Path(sys.argv[1]), Path(sys.argv[2])
    summary = []
    for case in (sys.argv[3:] or CASES):
        r = build(src, dest / case, case)
        summary.append({"case": case, "mutation": r.get("mutation", {}).get("field"), "target": r.get("mutation", {}).get("target"),
                        "manifests": r["manifests"]})
    print(json.dumps(summary, indent=1, default=str))
