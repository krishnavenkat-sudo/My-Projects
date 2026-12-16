import unittest

from offerlab.analyze import leakage, readout, what_if
from offerlab.simulate import simulate
from offerlab.stats import sample_size, two_prop


class OfferLabTest(unittest.TestCase):
    def test_z_test_matches_textbook_case(self):
        r = two_prop(100, 1000, 130, 1000)
        self.assertAlmostEqual(r["abs_lift"], 0.03)
        self.assertLess(r["p_value"], 0.05)
        self.assertGreater(r["p_value"], 0.01)

    def test_sample_size_is_sane(self):
        self.assertTrue(3000 < sample_size(0.30, 0.10) < 4000)

    def test_offer_lifts_returns_but_redemption_is_low(self):
        r = readout(simulate(8000))
        self.assertGreater(r["return"]["rel_lift"], 0.10)
        self.assertLess(r["return"]["p_value"], 0.01)
        self.assertLess(r["redemption_rate"], 0.08)

    def test_closed_store_offers_never_redeem(self):
        closed = next(x for x in leakage(simulate(8000)) if "closed" in x["segment"])
        self.assertEqual(closed["redeem_seg"], 0)

    def test_fixes_improve_redemption_monotonically(self):
        rates = [f["redeem_per_100_sent"] for f in what_if(6000)]
        self.assertEqual(rates, sorted(rates))
        self.assertGreater(rates[-1], 2.5 * rates[0])


if __name__ == "__main__":
    unittest.main()
