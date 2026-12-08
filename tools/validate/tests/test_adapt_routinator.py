import json
from adapt_routinator import adapt

raw = {"roas": [{"asn": "AS64496", "prefix": "192.0.2.0/24", "maxLength": 24}],
       "aspas": [{"customer": "AS64496", "providers": ["AS64497"]}]}
result = adapt(json.dumps(raw))
assert result == {"schema": 1, "vrps": [{"asn": 64496, "prefix": "192.0.2.0/24", "max_length": 24}],
                           "aspas": [{"customer_asn": 64496, "providers": [64497]}]}
try:
    adapt(json.dumps({"roas": raw["roas"]}))
except ValueError as exc:
    assert "missing explicit aspas" in str(exc)
else:
    raise AssertionError("missing stream accepted")
print("Routinator adapter contract: integer normalization and absent stream check passed")

