import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from expectgap.cli import main
from expectgap.expectations import EXPECTATIONS, SEGMENTS
from expectgap.score import score

ROOT = Path(__file__).resolve().parent.parent
KEYS = [e.key for e in EXPECTATIONS]


def company(answer="yyy", mix=None, **over):
    ans = {k: answer for k in KEYS}
    ans.update(over)
    return {"name": "T", "industry": "", "mix": mix or {"busy": 100}, "answers": ans, "initiatives": []}


class Scoring(unittest.TestCase):
    def test_meeting_everything_scores_zero_and_nothing_scores_by_importance(self):
        self.assertEqual(score(company("yyy")).index, 0)
        r = score(company("nnn"))
        expect = sum(SEGMENTS["busy"][1].values()) / 5 * 100 / len(KEYS)
        self.assertAlmostEqual(r.index, expect, places=0)

    def test_partly_counts_half(self):
        self.assertEqual(score(company(tell_me="ypn")).delivery["tell_me"], 50.0)

    def test_same_failures_hurt_cautious_customers_more(self):
        r = score(company(human="nnn", tell_me="nnn", be_right="nnn"))
        self.assertGreater(r.segment_index["cautious"], r.segment_index["ai_native"])

    def test_fix_first_lists_the_biggest_gaps_and_only_the_failing_checks(self):
        r = score(company(human="nnn", remember="ynn"))
        self.assertEqual([k for k, _, _ in r.fix_first][:2], ["human", "remember"])
        self.assertEqual(len(r.fix_first[1][2]), 2)


class Samples(unittest.TestCase):
    def test_sample_budgets_add_up_and_show_ai_theatre(self):
        for p in (ROOT / "companies").glob("*.json"):
            r = score(json.loads(p.read_text(encoding="utf-8")))
            self.assertEqual(sum(r.budget.values()), 100, p.name)
            self.assertGreaterEqual(r.budget["theatre"], 40, p.name)

    def test_every_expectation_is_sourced_and_weighted(self):
        for e in EXPECTATIONS:
            self.assertEqual(len(e.checks), 3)
            self.assertTrue(e.source[1].startswith("https://"))
            for _, weights in SEGMENTS.values():
                self.assertIn(weights[e.key], range(1, 6))

    def test_cli_scores_a_saved_audit(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            main(["score", str(ROOT / "companies" / "zoom-mobile.json")])
        self.assertIn("AI Expectation Gap Index", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
