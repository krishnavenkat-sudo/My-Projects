import random
import unittest

from tapflow.actors import Card, Issuer
from tapflow.flow import money_split, run_scenarios


class TapFlowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = {x.title: x for x in run_scenarios()}

    def test_small_tap_approved_without_pin(self):
        r = self.r["Coffee, tap and go"]
        self.assertEqual(r.code, "00")
        self.assertEqual(r.iso["CVM"], "NO_CVM")
        self.assertLess(r.total_ms, 800)

    def test_over_limit_needs_pin(self):
        self.assertEqual(self.r["Headphones, over the no-PIN limit"].code, "--")
        self.assertEqual(self.r["Headphones, PIN entered"].code, "00")

    def test_replayed_cryptogram_is_caught_by_counter(self):
        r = self.r["Fraudster replays the coffee cryptogram"]
        self.assertEqual(r.code, "05")
        self.assertIn(("Counter (ATC) moved forward: not a replay", False), r.checks)

    def test_tampered_amount_breaks_cryptogram(self):
        key = b"k"
        card = Card("4111110000000001", "4895370000000001", key)
        issuer = Issuer("X", {card.fpan: key}, {card.fpan: 10**9})
        chip = card.generate_ac(100_00, "ABCD1234")
        res = issuer.authorise(card.fpan, card.dpan, 9_999_00, chip)   # amount changed in flight
        self.assertEqual(res["code"], "05")

    def test_insufficient_funds_and_stand_in(self):
        self.assertEqual(self.r["TV, more than the available credit"].code, "51")
        self.assertIn("stand-in", self.r["Issuer down: snack under stand-in limit"].text)

    def test_money_split_adds_up(self):
        self.assertEqual(sum(a for _, a in money_split(1234_56)), 1234_56)

    def test_token_not_real_pan_in_message(self):
        self.assertIn("(token)", self.r["Coffee, tap and go"].iso["DE2 PAN"])


if __name__ == "__main__":
    unittest.main()
