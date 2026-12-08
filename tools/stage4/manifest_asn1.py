"""RFC 9286 manifest eContent (same definition as the earlier report's pipeline/manifest_regen.py)."""
from asn1crypto import core
class FileAndHash(core.Sequence):
    _fields = [("file", core.IA5String), ("hash", core.BitString)]
class FileList(core.SequenceOf):
    _child_spec = FileAndHash
class Manifest(core.Sequence):
    _fields = [("version", core.Integer, {"implicit": 0, "optional": True}), ("manifest_number", core.Integer),
               ("this_update", core.GeneralizedTime), ("next_update", core.GeneralizedTime),
               ("file_hash_alg", core.ObjectIdentifier), ("file_list", FileList)]