import unittest

from cardpulse.engine import CardPulse


def txn(i, ts, amount, mcc="5411", city="Hyderabad", country="IN", channel="POS", cat="Grocery"):
    return {"txn_id": f"T{i}", "card_id": "C1", "timestamp": ts, "amount": str(amount),
            "mcc": mcc, "category": cat, "city": city, "country": country,
            "channel": channel, "is_fraud": "0"}


class EngineTest(unittest.TestCase):
    def setUp(self):
        self.e = CardPulse()
        self.e.learn([txn(i, f"2026-10-{1 + i % 28:02d} 1{i % 9}:00:00", 500 + (i % 7) * 40)
                      for i in range(60)])

    def test_normal_purchase_is_approved(self):
        s = self.e.score(txn(100, "2026-11-20 12:00:00", 560))
        self.assertEqual(s.decision, "APPROVE")
        self.assertEqual(s.reasons, [])

    def test_impossible_travel_is_declined_with_reason(self):
        self.e.score(txn(101, "2026-11-20 12:00:00", 520))
        s = self.e.score(txn(102, "2026-11-20 12:40:00", 40000, mcc="5944", cat="Jewellery",
                             city="Miami", country="US"))
        self.assertEqual(s.decision, "DECLINE")
        self.assertIn("R03", s.reasons)
        self.assertIn("Miami", s.explanation)

    def test_card_testing_probes_are_caught(self):
        for k in range(3):
            self.e.score(txn(200 + k, f"2026-11-21 13:0{k * 2}:00", 3, mcc="5815",
                             cat="Digital goods / gift cards", channel="ECOM"))
        s = self.e.score(txn(210, "2026-11-21 13:10:00", 25000, mcc="5732",
                             cat="Electronics", channel="ECOM"))
        self.assertIn("R04", s.reasons)
        self.assertEqual(s.decision, "DECLINE")

    def test_suspicious_spend_does_not_poison_profile(self):
        before = self.e.profiles["C1"].mean
        self.e.score(txn(300, "2026-11-22 03:00:00", 90000, mcc="5732", cat="Electronics",
                         channel="ECOM"))
        self.assertEqual(self.e.profiles["C1"].mean, before)


if __name__ == "__main__":
    unittest.main()
