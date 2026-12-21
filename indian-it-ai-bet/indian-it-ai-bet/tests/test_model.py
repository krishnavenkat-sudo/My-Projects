import unittest
from dataclasses import replace

from itbet.model import MODELS, Scenario, adoption, break_even_adoption, cagr, load, run, sensitivity

FIRM = load()
NONE = Scenario("none", "No AI", 0.0, 2029.0)


class ModelTest(unittest.TestCase):
    def test_base_year_matches_inputs(self):
        for key in MODELS:
            y0 = run(FIRM, FIRM.scenario("messy"), key)[0]
            self.assertAlmostEqual(y0.revenue, FIRM.base_revenue_musd, places=3)
            self.assertAlmostEqual(y0.margin, 1 - FIRM.people_cost_ratio - FIRM.sga_ratio, places=3)

    def test_adoption_curve_hits_target(self):
        s = FIRM.scenario("fast")
        self.assertAlmostEqual(adoption(FIRM, s, FIRM.base_year), 0.0)
        self.assertAlmostEqual(adoption(FIRM, s, FIRM.horizon_year), s.adoption_by_horizon)

    def test_without_ai_all_models_grow_at_trend(self):
        for key in MODELS:
            self.assertAlmostEqual(cagr(run(FIRM, NONE, key)), FIRM.pre_ai_volume_growth, places=6)

    def test_more_adoption_hurts_headcount_x_rate(self):
        g = [cagr(run(FIRM, s, "tm")) for s in FIRM.scenarios]
        self.assertEqual(g, sorted(g, reverse=True))

    def test_pricing_models_rank_as_expected_under_adoption(self):
        for s in FIRM.scenarios:
            tm, out, pv = (run(FIRM, s, k)[-1].revenue for k in ("tm", "outcome", "pivot"))
            self.assertLess(tm, out)
            self.assertLess(out, pv)

    def test_break_even_is_where_growth_crosses_the_hurdle(self):
        be = break_even_adoption(FIRM, "tm")
        self.assertIsNotNone(be)
        at = cagr(run(FIRM, Scenario("x", "x", be, FIRM.scenario("messy").midpoint), "tm"))
        past = cagr(run(FIRM, Scenario("x", "x", be + 0.01, FIRM.scenario("messy").midpoint), "tm"))
        self.assertGreaterEqual(at, FIRM.priced_in_growth)
        self.assertLess(past, FIRM.priced_in_growth)

    def test_hurdle_above_trend_means_never(self):
        firm = replace(FIRM, priced_in_growth=0.10)
        self.assertIsNone(break_even_adoption(firm, "tm"))

    def test_sensitivity_sorted_by_swing(self):
        rows = sensitivity(FIRM, FIRM.scenario("messy"))
        swings = [abs(hi - lo) for _, lo, hi, _ in rows]
        self.assertEqual(swings, sorted(swings, reverse=True))


if __name__ == "__main__":
    unittest.main()
