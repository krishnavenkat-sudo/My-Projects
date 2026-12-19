import unittest

from chargeledger.client import safe_charge
from chargeledger.gateway import Gateway, Timeout
from chargeledger.simulate import run


class AlwaysTimeoutAfterCommit(Gateway):
    """Charges the card, then loses every response."""

    def __post_init__(self):
        super().__post_init__()
        self.p_timeout_after, self.p_timeout_before, self.p_unavailable = 1.0, 0.0, 0.0


class ChargeLedgerTest(unittest.TestCase):
    def test_same_key_never_charges_twice(self):
        gw = AlwaysTimeoutAfterCommit()
        card = {"status": "ok", "funds_next_day": True}
        res = safe_charge(gw, {"id": "S1", "amount": 50000}, card)
        self.assertEqual(len(gw.captures), 1)          # charged exactly once...
        self.assertGreater(gw.calls, 1)                 # ...despite several retries
        self.assertEqual(res["status"], "captured")     # replay returned the original result

    def test_without_key_timeouts_double_charge(self):
        gw = AlwaysTimeoutAfterCommit()
        card = {"status": "ok", "funds_next_day": True}
        for _ in range(3):
            try:
                gw.capture("S1", 50000, card)
            except Timeout:
                pass
        self.assertEqual(len(gw.captures), 3)

    def test_hard_decline_is_not_retried(self):
        gw = Gateway(p_timeout_after=0, p_timeout_before=0, p_unavailable=0)
        res = safe_charge(gw, {"id": "S2", "amount": 100}, {"status": "hard_decline", "funds_next_day": False})
        self.assertEqual((res["code"], gw.calls), ("HARD", 1))

    def test_day_comparison(self):
        naive, safe = run("naive", 1500), run("safe", 1500)
        self.assertGreater(len(naive["recon"]["double_charged"]), 20)
        self.assertEqual(len(safe["recon"]["double_charged"]), 0)
        self.assertEqual(len(safe["recon"]["charged_but_we_think_failed"]), 0)
        self.assertLess(len(safe["recon"]["unpaid"]), len(naive["recon"]["unpaid"]))


if __name__ == "__main__":
    unittest.main()
