import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from free_tier_ledger.core import Item, Ledger, LedgerError, health_check, render_markdown


def make_ledger() -> Ledger:
    return Ledger(items=[
        Item(name="GPU hours", status="verified", quota="36h",
             last_verified="2026-12-20"),
        Item(name="Free VM", status="waiting", waiting_since="2026-11-01",
             next_action="finish card verification"),
        Item(name="API credits", status="lead", expires_at="2027-01-05"),
        Item(name="Old coupon", status="verified", last_verified="2026-10-01",
             expires_at="2026-12-01"),
    ])


class CountsTest(unittest.TestCase):
    def test_three_counts_with_denominator(self):
        ledger = make_ledger()
        self.assertEqual(
            ledger.counts(),
            {"verified": 2, "waiting": 1, "lead": 1, "total": 4},
        )
        self.assertIn("4 total: 2 verified", ledger.summary_line())


class ValidationTest(unittest.TestCase):
    def test_verified_requires_last_verified(self):
        with self.assertRaises(LedgerError):
            Item.from_dict({"name": "x", "status": "verified"}, 1)

    def test_waiting_requires_next_action(self):
        with self.assertRaises(LedgerError):
            Item.from_dict({"name": "x", "status": "waiting"}, 1)

    def test_bad_status_and_bad_date_rejected(self):
        with self.assertRaises(LedgerError):
            Item.from_dict({"name": "x", "status": "owned"}, 1)
        with self.assertRaises(LedgerError):
            Item.from_dict({"name": "x", "expires_at": "next week"}, 1)

    def test_duplicate_names_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ledger.json"
            path.write_text(json.dumps({"items": [
                {"name": "A"}, {"name": "a"},
            ]}), encoding="utf-8")
            with self.assertRaises(LedgerError):
                Ledger.load(path)

    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ledger.json"
            make_ledger().save(path)
            loaded = Ledger.load(path)
            self.assertEqual(loaded.counts()["total"], 4)
            self.assertEqual(loaded.items[0].quota, "36h")


class HealthCheckTest(unittest.TestCase):
    def test_findings(self):
        findings = health_check(make_ledger(), today=date(2026, 12, 30))
        by_level = {(f.level, f.item) for f in findings}
        self.assertIn(("expired", "Old coupon"), by_level)
        self.assertIn(("expiring", "API credits"), by_level)
        self.assertIn(("stuck", "Free VM"), by_level)
        self.assertIn(("stale", "Old coupon"), by_level)
        # Recently verified item produces no finding.
        self.assertNotIn("GPU hours", {f.item for f in findings})


class ReportTest(unittest.TestCase):
    def test_markdown_report(self):
        text = render_markdown(make_ledger(), today=date(2026, 12, 30))
        self.assertIn("**4 total: 2 verified in use, 1 waiting", text)
        self.assertIn("## Verified in use (2/4)", text)
        self.assertIn("[expired] **Old coupon**", text)


if __name__ == "__main__":
    unittest.main()
