import unittest

from cardsdash.metrics import book_dpd_ex_partner, headline, spend_tree, status, vintage_curves
from cardsdash.portfolio import simulate


class DashboardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.months = simulate(existing=6000)

    def test_five_headline_metrics(self):
        self.assertEqual(len(headline(self.months[-1])), 5)

    def test_partner_vintages_are_much_worse(self):
        vc = vintage_curves(self.months)
        self.assertGreater(vc["QuickPay partner"][5], 2.5 * vc["Branch + digital"][5])

    def test_partner_drives_book_delinquency(self):
        self.assertGreater(headline(self.months[-1])["30+ DPD (% of receivables)"], book_dpd_ex_partner(self.months[-1]))

    def test_fraud_spike_is_flagged(self):
        self.assertEqual(status("Fraud loss (bps of spend)", headline(self.months[-1])["Fraud loss (bps of spend)"]), "critical")

    def test_status_thresholds(self):
        self.assertEqual(status("Active rate", 0.60), "good")
        self.assertEqual(status("30+ DPD (% of receivables)", 0.037), "warning")
        self.assertEqual(status("30+ DPD (% of receivables)", 0.05), "critical")

    def test_spend_tree_shares_sum_to_one(self):
        shares = [s for *_, s in spend_tree(self.months[-2], self.months[-1])]
        self.assertAlmostEqual(sum(shares), 1.0, places=6)


if __name__ == "__main__":
    unittest.main()
