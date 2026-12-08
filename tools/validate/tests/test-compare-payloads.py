"""Contract tests for the portable comparator; not validator evidence."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CHECKER = Path(__file__).resolve().parent.parent / "compare-payloads.py"
BASE = {"schema": 1, "vrps": [{"prefix": "2001:db8::/32", "max_length": 48, "asn": 64496}],
        "aspas": [{"customer_asn": 64496, "providers": [64497, 64498]}]}


class ComparatorTests(unittest.TestCase):
    def assert_case(self, details, expected_exit, left=BASE):
        with tempfile.TemporaryDirectory() as tmp:
            a = Path(tmp) / "a.json"
            b = Path(tmp) / "b.json"
            a.write_text(json.dumps(left), encoding="utf-8")
            b.write_text(json.dumps(details), encoding="utf-8")
            p = subprocess.run([sys.executable, CHECKER, a, b, "--require-nonempty"],
                               capture_output=True, text=True, timeout=5)
        self.assertEqual(p.returncode, expected_exit, p.stdout + p.stderr)
        return json.loads(p.stdout)

    def test_normalizes_order_and_address_text(self):
        rhs = copy.deepcopy(BASE)
        rhs["vrps"][0]["prefix"] = "2001:0DB8:0000::/32"
        rhs["aspas"][0]["providers"].reverse()
        self.assertEqual(self.assert_case(rhs, 0)["status"], "pass")

    def test_same_count_different_vrp(self):
        rhs = copy.deepcopy(BASE)
        rhs["vrps"][0]["asn"] += 1
        self.assertEqual(len(self.assert_case(rhs, 1)["checks"]["vrps"]["right_only"]), 1)

    def test_same_count_different_aspa(self):
        rhs = copy.deepcopy(BASE)
        rhs["aspas"][0]["providers"][1] += 1
        self.assertEqual(len(self.assert_case(rhs, 1)["checks"]["aspas"]["left_only"]), 1)

    def test_missing_is_unmeasurable(self):
        rhs = copy.deepcopy(BASE)
        del rhs["aspas"]
        self.assertEqual(self.assert_case(rhs, 2)["status"], "not_measurable")

    def test_empty_positive_fixture_fails_even_when_equal(self):
        rhs = {**BASE, "aspas": []}
        self.assert_case(rhs, 1, left=rhs)

    def test_duplicate_same_record_fails_even_when_equal(self):
        rhs = copy.deepcopy(BASE)
        rhs["vrps"] *= 2
        self.assert_case(rhs, 1, left=rhs)

    def test_conflicting_customer_fails_even_when_equal(self):
        rhs = copy.deepcopy(BASE)
        rhs["aspas"].append({"customer_asn": 64496, "providers": [64500]})
        self.assert_case(rhs, 1, left=rhs)


if __name__ == "__main__":
    unittest.main(verbosity=2)

