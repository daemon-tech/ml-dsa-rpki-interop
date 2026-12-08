"""Convert pinned Routinator JSON; reject missing ASPA mode."""
import argparse
import hashlib
import json
import re
from pathlib import Path


def asn(text, *, allow_zero=False):
    if not isinstance(text, str) or not re.fullmatch(r"AS(?:0|[1-9][0-9]{0,9})", text):
        raise ValueError(f"invalid ASN string: {text!r}")
    value = int(text[2:])
    if value > 2**32-1 or (value == 0 and not allow_zero):
        raise ValueError(f"ASN out of range: {text!r}")
    return value


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON member: {key}")
        result[key] = value
    return result


def providers(row):
    if not isinstance(row["providers"], list):
        raise ValueError("providers is not an array")
    values = [asn(p, allow_zero=True) for p in row["providers"]]
    if 0 in values and values != [0]:
        raise ValueError("AS0 provider must appear alone")
    return values


def adapt(data):
    raw = json.loads(data, object_pairs_hook=unique_keys)
    if not isinstance(raw, dict):
        raise ValueError("expected an object")
    for field in ("roas", "aspas"):
        if not isinstance(raw.get(field), list):
            raise ValueError(f"missing explicit {field} list; check output mode")
    return {"schema": 1,
            "vrps": [{"prefix": row["prefix"], "max_length": row["maxLength"], "asn": asn(row["asn"], allow_zero=True)}
                     for row in raw["roas"]],
            "aspas": [{"customer_asn": asn(row["customer"]), "providers": providers(row)}
                      for row in raw["aspas"]]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        data = args.input.read_bytes()
        payload = adapt(data)
        with args.output.open("x", encoding="utf-8") as out:
            json.dump(payload, out, sort_keys=True, separators=(",", ":"))
            out.write("\n")
    except (OSError, KeyError, TypeError, ValueError) as err:
        parser.exit(2, f"{err}\n")
    print(json.dumps({"input_sha256": hashlib.sha256(data).hexdigest(),
                      "vrps": len(payload["vrps"]), "aspas": len(payload["aspas"])}))


if __name__ == "__main__":
    main()


