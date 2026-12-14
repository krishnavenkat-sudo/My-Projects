import unittest

from detective.analyze import investigate, technical_sr
from detective.brief import template
from detective.generate import generate


class DetectiveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.f = investigate(generate(per_day=30_000))

    def test_drop_is_detected(self):
        self.assertGreater(self.f["base_sr"] - self.f["today_sr"], 0.04)

    def test_finds_both_hidden_causes_not_the_symptom(self):
        found = {c["segment"].value for c in self.f["causes"][:2]}
        self.assertEqual(found, {"Zippy 7.4.0", "Deccan Bank"})

    def test_bank_outage_is_pinned_to_evening(self):
        bank = next(c for c in self.f["causes"] if c["segment"].value == "Deccan Bank")
        self.assertTrue(set(bank["hours"]) <= set(range(17, 24)))
        self.assertEqual(bank["segment"].top_code, "U68")

    def test_customer_declines_excluded_from_technical_sr(self):
        rows = [{"resp_code": "00"}, {"resp_code": "Z9"}, {"resp_code": "U68"}]
        self.assertEqual(technical_sr(rows), 0.5)

    def test_brief_recommends_rollback(self):
        self.assertIn("roll back", template(self.f))


if __name__ == "__main__":
    unittest.main()
