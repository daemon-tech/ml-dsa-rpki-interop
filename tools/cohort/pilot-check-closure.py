"""Deterministic structural closure of the pilot candidate list; no re-signing or validation."""
import collections
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys
import tarfile
from asn1crypto import cms, x509
from manifest_regen import Manifest

def require(test, reason):
    if not test:
        raise ValueError(reason)

def ak(data):
    return data.authority_key_identifier

def sha(data):
    return hashlib.sha256(data).hexdigest()

arg = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8-sig"))
reference = Path(sys.argv[3]).read_bytes()
require(sha(reference) == arg["input_sha256"], "manifest provenance mismatch")
expected = {name[2:]: digest for digest, name in
            (line.split("  ", 1) for line in reference.decode().splitlines())}
wanted_pp = {row["publication_point"] for row in arg["first_candidates"]}
certs = collections.defaultdict(list)
by_name = collections.defaultdict(list)
objects = {}
by_pp = collections.defaultdict(list)
with tarfile.open(sys.argv[1], "r|gz") as archive:
    for m in archive:
        if not m.isfile():
            continue
        p = PurePosixPath(m.name)
        require(p.parts[0] == "original" and ".." not in p.parts, "unexpected archive path")
        short = str(p.relative_to("original"))
        if p.suffix.lower() not in {".cer", ".mft", ".crl", ".roa", ".asa", ".aspa"}:
            continue
        f = archive.extractfile(m)
        data = f.read()
        require(short not in objects, "duplicate object path")
        objects[short] = data
        by_name[p.name].append(short)
        by_pp[str(p.relative_to("original").parent)].append(short)
        if p.suffix.lower() == ".cer":
            cert = x509.Certificate.load(data, strict=True)
            if cert.ca and cert.key_identifier:
                certs[cert.key_identifier].append((short, cert))

def sd(path):
    return cms.ContentInfo.load(objects[path], strict=True)["content"]

def ee(path):
    c = sd(path)["certificates"]
    require(len(c) == 1 and c[0].name == "certificate", "CMS does not carry exactly one EE")
    return c[0].chosen

def authority_ref(cert):
    val = cert.authority_information_access_value
    uri = [x["access_location"].native for x in val or [] if x["access_method"].native == "ca_issuers"]
    return uri[0] if len(uri) == 1 else None

def manifest_ref(cert):
    val = cert.subject_information_access_value
    uris = [x["access_location"].native for x in val or []
            if x["access_method"].dotted == "1.3.6.1.5.5.7.48.10"]
    require(len(uris) == 1 and isinstance(uris[0], str), "CA manifest SIA missing/ambiguous")
    return uris[0].rsplit("/", 1)[-1]

def parent_of(cert):
    aki = ak(cert)
    if not aki:
        return None
    aia = authority_ref(cert)
    matches = [(p, c) for p, c in certs.get(aki, ()) if c.subject.dump() == cert.issuer.dump()]
    if aia:
        same_name = [(p, c) for p, c in matches if p.rsplit("/", 1)[-1] == aia.rsplit("/", 1)[-1]]
        if same_name:
            matches = same_name
    if not matches:
        return None
    distinct = {sha(objects[p]) for p, _ in matches}
    require(len(distinct) == 1, "ambiguous issuer cert")
    return min(matches, key=lambda x:x[0])

def membership(mft):
    manifest = Manifest.load(sd(mft)["encap_content_info"]["content"].contents, strict=True)
    require(manifest["file_hash_alg"].dotted == "2.16.840.1.101.3.4.2.1", "unexpected manifest hash algorithm")
    parent = PurePosixPath(mft).parent
    found = set()
    for entry in manifest["file_list"]:
        name = entry["file"].native
        require(PurePosixPath(name).name == name and name not in {".",".."}, "invalid manifest filename")
        path = str(parent / name)
        require(path in objects and path not in found, "incomplete manifest membership")
        require(entry["hash"].contents == bytes([0]) + hashlib.sha256(objects[path]).digest(),
                "manifest file hash mismatch")
        found.add(path)
    return found

def examine(row):
    pp = row["publication_point"]
    paths = by_pp[pp]
    mft, = (p for p in paths if p.lower().endswith(".mft"))
    manifest_members = membership(mft)
    require(manifest_members == set(paths) - {mft}, "unlisted object at candidate publication point")
    first = parent_of(ee(mft))
    require(first is not None, "leaf issuer CA unavailable")
    leaf_key = first[1].key_identifier
    for p in paths:
        if p.lower().endswith((".roa", ".asa", ".aspa")):
            require(ak(ee(p)) == leaf_key, "leaf payload issuer differs")
    chain = []
    used = set(paths)
    cursor = first
    child_path = None
    while cursor is not None:
        p, cert = cursor
        require(p not in {item["certificate"] for item in chain}, "issuer cycle")
        mn = manifest_ref(cert)
        matching_mft = [m for m in by_name.get(mn, ()) if ak(ee(m)) == cert.key_identifier]
        if child_path:
            matching_mft = [m for m in matching_mft
                            if PurePosixPath(m).parent == PurePosixPath(child_path).parent]
        require(len(matching_mft) == 1, "issuer manifest missing or ambiguous")
        cm = matching_mft[0]
        members = membership(cm)
        if child_path:
            require(child_path in members, "issuer manifest doesn't list chained child certificate")
        own_crls = [m for m in members if m.lower().endswith(".crl")]
        require(len(own_crls) == 1, "ambiguous or missing issuer CRL")
        chain.append({"certificate":p,"manifest":cm,"crl":own_crls[0],
                      "source_manifest_entries":len(members)})
        used.update((p, cm, own_crls[0]))
        child_path = p
        cursor = parent_of(cert)
    require(len(chain) >= 2, "fewer than two source CAs in chain")
    require(all(expected.get(p) == sha(objects[p]) for p in used), "source object checksum mismatch")
    return {"publication_point":pp,"chain":chain,"source_sha256":{p:expected[p] for p in sorted(used)},
            "boundary":"highest available source CA is the study boundary; original root validation not asserted"}

rows=[]
for row in arg["first_candidates"]:
    try:
        outcome=examine(row)
        rows.append({"status":"first structurally eligible", **outcome})
        break
    except (ValueError, KeyError) as err:
        rows.append({"status":"excluded","publication_point":row["publication_point"],"reason":str(err)})
print(json.dumps({"outcomes":rows, "CA_keys_indexed":len(certs),
                  "scope":"original offline structural inspection, not validator evidence"}, indent=2))

