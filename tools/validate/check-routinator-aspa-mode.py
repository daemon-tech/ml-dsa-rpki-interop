"""Replay a known synthetic fixture with Routinator ASPA export enabled."""
import importlib.util
import json
import sys
import tempfile
from pathlib import Path

lab = Path("/lab")
original = lab / "tools/routinator_experimental_matrix.py"
marker = '"no-rir-tals = true\\n"'
source = original.read_text()
assert source.count(marker) == 1, "pinned source no longer matches replay assumption"
source = source.replace(marker, '"no-rir-tals = true\\n" "enable-aspa = true\\n"')
sys.path.insert(0, str(original.parent))
namespace = {"__name__": "routinator_experimental_matrix", "__file__": str(original)}
exec(compile(source, str(original), "exec"), namespace)
with tempfile.TemporaryDirectory(prefix="stage0-aspa-mode-") as directory:
    work = Path(directory)
    result = namespace["run_case"](
        lab / "local/upstream/routinator/target/debug/routinator",
        lab / "local/e2e/rp-matrix-pure/testdata/validator/ml-dsa-65",
        "mldsa-rpki-aspa-mode", True, work, 28873,
    )
    raw = json.loads((work / "mldsa-rpki-aspa-mode-experimental/vrps.json").read_text())
    assert result["returncode"] == 0, result
    assert result["vrp_count"] == 2, result
    assert raw.get("aspas") == [], raw
    print(json.dumps({"result": result, "raw": raw, "scope": "export mode check only; fixture has no ASPAs"}, indent=2))

