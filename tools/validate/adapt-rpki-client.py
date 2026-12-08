"""Convert pinned rpki-client JSON to the payload comparison schema of this study."""
import argparse
import hashlib
import json
from pathlib import Path


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON member: {key}")
        result[key] = value
    return result


def adapt(data):
    raw = json.loads(data, object_pairs_hook=unique_keys)
    if not isinstance(raw, dict):
        raise ValueError("expected an object")
    for field in ("roas", "aspas"):
        if not isinstance(raw.get(field), list):
            raise ValueError(f"missing explicit {field} list")
    return {
        "schema": 1,
        "vrps": [{"prefix": row["prefix"], "max_length": row["maxLength"], "asn": row["asn"]}
                 for row in raw["roas"]],
        "aspas": [{"customer_asn": row["customer_asid"], "providers": row["providers"]}
                  for row in raw["aspas"]],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        data = args.input.read_bytes()
        payload = adapt(data)
        # Preserve raw input and never overwrite an artifact.
        with args.output.open("x", encoding="utf-8") as out:
            json.dump(payload, out, sort_keys=True, separators=(",", ":"))
            out.write("\n")
    except (OSError, KeyError, TypeError, ValueError) as err:
        parser.exit(2, f"{err}\n")
    print(json.dumps({"input_sha256": hashlib.sha256(data).hexdigest(),
                      "vrps": len(payload["vrps"]), "aspas": len(payload["aspas"])}))


if __name__ == "__main__":
    main()

