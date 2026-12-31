import unittest

from agentpath.assess import QUESTIONS, parse, score
from agentpath.cohort import simulate, summarise
from agentpath.curriculum import BY_ID, MODULES, ROLES
from agentpath.labs.checks import run_check
from agentpath.planner import build

PERFECT = [q.answer for q in QUESTIONS]


class Assessment(unittest.TestCase):
    def test_level_is_the_streak_from_the_easiest_question(self):
        self.assertEqual(set(score(PERFECT).values()), {3})
        wrong_first = list(PERFECT)
        wrong_first[0] = (wrong_first[0] + 1) % 3   # miss the easy basics question
        self.assertEqual(score(wrong_first)["basics"], 0)  # getting harder ones right doesn't count

    def test_parse_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            parse("ABC")


class Planner(unittest.TestCase):
    def test_prerequisites_always_come_first_and_capstone_last(self):
        for role in ROLES:
            plan = build(role, {})
            order = [m.mid for w in plan.weeks for m in w]
            for i, mid in enumerate(order):
                for p in BY_ID[mid].prereqs:
                    self.assertIn(p, order[:i] if p in order else [p], (role, mid, p))
            self.assertEqual(order[-1], "M16")

    def test_experts_get_a_short_plan_beginners_a_long_one(self):
        expert, novice = build("finance", score(PERFECT)), build("finance", {})
        self.assertEqual([m.mid for w in expert.weeks for m in w], ["M16"])
        self.assertGreater(novice.hours, 15)

    def test_weeks_respect_the_hour_budget_except_a_single_big_module(self):
        for w in build("eng", {}, 3).weeks:
            self.assertTrue(sum(m.hours for m in w) <= 3.01 or len(w) == 1)


class Labs(unittest.TestCase):
    def test_solutions_pass_and_stubs_do_not(self):
        for n in (1, 2, 3):
            self.assertTrue(all(ok for ok, _ in run_check(n, "solutions")), n)
            self.assertFalse(all(ok for ok, _ in run_check(n, "exercises")), n)


class Cohort(unittest.TestCase):
    def test_company_view_is_reproducible_and_complete(self):
        a, b = summarise(simulate()), summarise(simulate())
        self.assertEqual(a["total_hours"], b["total_hours"])
        self.assertEqual(a["people"], 180)
        self.assertEqual(a["demand"][0][0].mid, "M16")
        self.assertTrue(all(m.url.startswith("https://") for m in MODULES if m.url))


if __name__ == "__main__":
    unittest.main()
