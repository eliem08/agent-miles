"""agent-miles: the merchant pays the platform per 1,000 points issued, invoiced through Stripe."""

import contextlib
import io
import os
import tempfile
import unittest
from unittest import mock

from agent_miles.__main__ import main


class FakeStripe:
    def __init__(self):
        self.calls = []

    def __call__(self, method, path, key, form=None, idempotency_key=None):
        self.calls.append((path, dict(form or {})))
        if path == "/customers":
            return {"id": "cus_acme"}
        if path == "/invoices":
            return {"id": f"in_{len(self.calls)}"}
        if path.endswith("/finalize"):
            return {"amount_due": int(self.calls[-2][1]["amount"]), "status": "open"}
        return {}


class BillingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = os.path.join(self.tmp.name, "miles.json")

    def tearDown(self):
        self.tmp.cleanup()

    def cli(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = main([*argv, "--store", self.store])
        return code, out.getvalue()

    def test_fee_changes_apply_from_then_on_and_invoices_cover_the_difference(self):
        self.cli("program-init", "Acme Outdoors")
        self.cli("join", "ana")
        self.cli("purchase", "ana", "200")  # 700 points with the first-purchase bonus, before any fee
        self.assertIn("fees to date $0.00", self.cli("billing-rate", "--per-1000", "2")[1])
        self.cli("purchase", "ana", "300")  # 300 points at $2 per 1,000
        self.cli("billing-rate", "--per-1000", "3")
        self.cli("purchase", "ana", "1000")  # 1,000 points at $3 per 1,000
        self.cli("redeem", "ana", "nothing")  # spending points does not change what was issued
        self.assertIn(
            "2,000 points issued so far; $3.00 per 1,000 points; fees to date $3.60", self.cli("billing-rate")[1]
        )
        fake = FakeStripe()
        with (
            mock.patch.dict(os.environ, {"INVOICE_STRIPE_KEY": "sk_test_x"}),
            mock.patch("agent_miles.invoicing._call", fake),
        ):
            self.cli("billing-customer", "Acme Outdoors", "--email", "finance@acme.example")
            _, out = self.cli("invoice-send")
            self.assertIn("invoiced Acme Outdoors 3.60 USD", out)
            self.cli("purchase", "ana", "1000")
            _, out = self.cli("invoice-send")
            self.assertIn("invoiced Acme Outdoors 3.75 USD", out)  # only the new points (1,250 at the higher tier)
        amounts = [form["amount"] for path, form in fake.calls if path == "/invoiceitems"]
        self.assertEqual(amounts, ["360", "375"])

    def test_refusals(self):
        self.assertIn("program-init first", self.cli("billing-rate", "--per-1000", "2")[1])
        self.cli("program-init", "Acme")
        self.assertIn("between 0 and 1000", self.cli("billing-rate", "--per-1000", "-1")[1])
        self.assertIn("no fee set", self.cli("billing-rate")[1])
        self.assertEqual(self.cli("invoice-send", "--dry-run")[1].strip(), "nothing owed above the minimum")


if __name__ == "__main__":
    unittest.main()
