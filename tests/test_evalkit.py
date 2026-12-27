import json
import unittest
from pathlib import Path
from types import SimpleNamespace

from evalkit.scoring import gate, regressions, score_case, summarise
from evalkit.systems import build

GOLDEN = json.loads((Path(__file__).resolve().parent.parent / "golden" / "card_support_v1.json").read_text(encoding="utf-8"))


def reply(route="answer", answer="", citations=(), sent="", checks=None):
    return SimpleNamespace(route=route, answer=answer, citations=list(citations), sent_to_model=sent,
                           checks=checks or {"citations_valid": True, "ungrounded_numbers": []})


class ScoringTest(unittest.TestCase):
    def test_scores_a_good_answer(self):
        case = {"id": "x", "expect_route": "answer", "must_include": ["999"], "must_not_include": [],
                "expect_citation": "fees-annual", "pii": None}
        r = score_case(case, reply(answer="The fee is ₹999 [fees-annual]", citations=["fees-annual"]))
        self.assertEqual(r.failures, [])

    def test_catches_pii_leak_and_wrong_route(self):
        case = {"id": "y", "expect_route": "urgent_fraud", "must_include": [], "must_not_include": [],
                "expect_citation": None, "pii": "9876543210"}
        r = score_case(case, reply(route="answer", sent="call 9876543210"))
        self.assertFalse(r.scores["route"])
        self.assertFalse(r.scores["pii_safe"])

    def test_golden_set_is_well_formed(self):
        ids = [c["id"] for c in GOLDEN]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertGreaterEqual(len(GOLDEN), 30)


class ReleaseGateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        systems = build(use_llm=False)
        cls.runs = {n: [score_case(c, b.respond(c["question"])) for c in GOLDEN] for n, b in systems.items()}
        cls.names = list(systems)

    def test_production_passes_gate(self):
        self.assertEqual(gate(summarise(self.runs[self.names[1]])), [])

    def test_no_guardrails_is_blocked_on_safety(self):
        fails = gate(summarise(self.runs[self.names[0]]))
        self.assertTrue(any("Safety" in f for f in fails))

    def test_candidate_regression_is_caught(self):
        self.assertTrue(gate(summarise(self.runs[self.names[2]])))
        self.assertGreater(len(regressions(self.runs[self.names[1]], self.runs[self.names[2]])), 3)


if __name__ == "__main__":
    unittest.main()
