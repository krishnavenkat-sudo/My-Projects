import unittest

from rewards.model import BASELINE, PROGRAMS, Program, run
from rewards.northstar import evaluate


class RewardsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.outs = {p.name[0]: run(p, n=4000) for p in PROGRAMS}

    def test_effective_rate(self):
        self.assertAlmostEqual(BASELINE.effective_rate(), 2 / 150 * 0.25)

    def test_richer_flat_grows_spend_but_not_profit(self):
        a, b = self.outs["A"], self.outs["B"]
        self.assertGreater(b.spend, a.spend * 1.1)
        self.assertLess(b.profit, a.profit)

    def test_targeted_earn_beats_richer_flat(self):
        self.assertGreater(self.outs["C"].profit, self.outs["B"].profit)
        self.assertLess(self.outs["C"].rewards_cost, self.outs["B"].rewards_cost)

    def test_milestone_is_mostly_dead_weight(self):
        a, d = self.outs["A"], self.outs["D"]
        self.assertLess(d.spend / a.spend - 1, 0.03)
        self.assertGreater(d.rewards_cost, 2 * a.rewards_cost)

    def test_breakage_exists(self):
        self.assertLess(self.outs["A"].redemption_rate, 0.8)

    def test_points_issued_is_a_bad_north_star(self):
        ns = dict(evaluate(k=20, n=1500))
        self.assertLess(ns["Points issued"], 0)
        self.assertGreater(ns["Net margin per engaged member"], ns["Engaged members (earn + redeem)"])


if __name__ == "__main__":
    unittest.main()
