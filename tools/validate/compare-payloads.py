"""Compare explicit v1 normalized validator exports; fail closed on missing data."""
import argparse
import collections
import hashlib
import ipaddress
import json
from pathlib import Path


def asn(value, *, allow_zero=False):
    if type(value) is not int or not (0 if allow_zero else 1) <= value <= 2**32-1:
        raise ValueError(f"invalid ASN: {value!r}")
    return value


def vrp(row):
    if set(row) != {"prefix", "max_length", "asn"}:
        raise ValueError("unexpected VRP fields")
    if not isinstance(row["prefix"], str) or "/" not in row["prefix"]:
        raise ValueError("VRP prefix must be CIDR")
    net = ipaddress.ip_network(row["prefix"], strict=True)
    length = row["max_length"]
    if type(length) is not int or not net.prefixlen <= length <= net.max_prefixlen:
        raise ValueError(f"invalid max length: {length!r}")
    return str(net), length, asn(row["asn"], allow_zero=True)


def aspa(row):
    if set(row) != {"customer_asn", "providers"} or not isinstance(row["providers"], list):
        raise ValueError("unexpected ASPA fields")
    providers = tuple(sorted(asn(n, allow_zero=True) for n in row["providers"]))
    if not providers or len(providers) != len(set(providers)):
        raise ValueError("empty or duplicate ASPA provider list")
    if 0 in providers and providers != (0,):
        raise ValueError("AS0 provider must appear alone")
    return asn(row["customer_asn"]), providers


def digest(rows):
    encoded = json.dumps(sorted(rows), separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(encoded.encode("ascii")).hexdigest()


def no_duplicate_members(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate JSON member: {key}")
        out[key] = value
    return out


def read_artifact(path):
    data = path.read_bytes()
    item = json.loads(data, object_pairs_hook=no_duplicate_members)
    if not isinstance(item, dict) or type(item.get("schema")) is not int or item["schema"] != 1:
        raise ValueError("expected schema version 1")
    if set(item) != {"schema", "vrps", "aspas"}:
        raise ValueError("both explicit payload streams are required")
    parsed = {}
    for field, converter in (("vrps", vrp), ("aspas", aspa)):
        if not isinstance(item[field], list):
            raise ValueError(f"{field} is not a list")
        if any(not isinstance(row, dict) for row in item[field]):
            raise ValueError(f"{field} must contain objects")
        parsed[field] = collections.Counter(converter(row) for row in item[field])
    return parsed, hashlib.sha256(data).hexdigest()


def compare(left, right, require_nonempty):
    result = {}
    for name in ("vrps", "aspas"):
        a, b = left[name], right[name]
        duplicates_a = sorted(key for key, count in a.items() if count > 1)
        duplicates_b = sorted(key for key, count in b.items() if count > 1)
        conflicts_a, conflicts_b = [], []
        if name == "aspas":
            conflicts_a = sorted(k for k, n in collections.Counter(x[0] for x in a).items() if n > 1)
            conflicts_b = sorted(k for k, n in collections.Counter(x[0] for x in b).items() if n > 1)
        only_a, only_b = sorted(a.keys() - b.keys()), sorted(b.keys() - a.keys())
        result[name] = {
            "pass": not any((only_a, only_b, duplicates_a, duplicates_b, conflicts_a, conflicts_b))
                    and (not require_nonempty or bool(a and b)),
            "left_count": sum(a.values()), "right_count": sum(b.values()),
            "left_canonical_sha256": digest(a), "right_canonical_sha256": digest(b),
            "left_only": only_a, "right_only": only_b,
            "left_duplicates": duplicates_a, "right_duplicates": duplicates_b,
            "left_conflicting_customers": conflicts_a, "right_conflicting_customers": conflicts_b,
        }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("left", type=Path)
    parser.add_argument("right", type=Path)
    parser.add_argument("--require-nonempty", action="store_true", help="positive fixture must export both kinds")
    args = parser.parse_args()
    try:
        left, left_hash = read_artifact(args.left)
        right, right_hash = read_artifact(args.right)
    except (OSError, ValueError, UnicodeError) as err:
        print(json.dumps({"status": "not_measurable", "reason": str(err)}))
        return 2
    checks = compare(left, right, args.require_nonempty)
    passed = all(row["pass"] for row in checks.values())
    print(json.dumps({"status": "pass" if passed else "fail", "left_input_sha256": left_hash,
                      "right_input_sha256": right_hash, "checks": checks}, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())


