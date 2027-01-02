import unittest

from autonomy.decide import decide
from autonomy.model import LEVELS, Process, best, inr, outcome
from autonomy.processes import BY_KEY, PROCESSES

TOY = Process("toy", "Toy", 1000, 10, 600, .02, 1000, 5, 10000, 1000, 990, False)


class CostModel(unittest.TestCase):
    def test_human_only_is_just_wages_plus_human_errors(self):
        o = outcome(TOY, 0, .99)
        self.assertAlmostEqual(o.cost, 10 * 600 / 60 + .02 * 1000)

    def test_more_autonomy_lets_more_errors_through(self):
        through = [outcome(TOY, lv, .95).uncaught for lv in (2, 3, 4)]
        self.assertEqual(through, sorted(through))

    def test_a_perfect_agent_goes_fully_autonomous(self):
        self.assertEqual(best(TOY, 1.0).level, 4)

    def test_expensive_errors_keep_a_person_approving(self):
        nda = BY_KEY["nda"]
        self.assertEqual(best(nda, nda.pilot_ok / nda.pilot_n).level, 2)


class EvidenceRule(unittest.TestCase):
    def test_small_pilots_hold_autonomy_back(self):
        d = decide(BY_KEY["it"])   # 198/200 right: full autonomy on paper, not yet on evidence
        self.assertEqual(LEVELS[d.naive_level], "Full autonomy")
        self.assertLess(d.level, d.naive_level)
        self.assertEqual(d.unlock[0], 4)

    def test_low_volume_processes_stay_human(self):
        self.assertEqual(decide(BY_KEY["board"]).level, 0)

    def test_recommended_levels_are_safe_and_save_money(self):
        for p in PROCESSES:
            d = decide(p)
            if d.level:
                self.assertGreaterEqual(d.p_safe[d.level], .9, p.key)
                self.assertGreater(d.saving_year[0], 0, p.key)
        self.assertEqual(inr(-2.93e7), "−₹2.9 cr")


if __name__ == "__main__":
    unittest.main()
