import json
import unittest
from pathlib import Path

from hookforge.agent import MAX_ROUNDS, run
from hookforge.cli import overeager
from hookforge.extract import extract
from hookforge.grade import grade
from hookforge.tools import Hook, drop_cliches

SAMPLES = Path(__file__).resolve().parent.parent / "samples"
MULE = (SAMPLES / "mulenet.md").read_text(encoding="utf-8")


class Gate(unittest.TestCase):
    def test_invented_number_hype_and_names_are_refused(self):
        for bad in ["Banks lose ₹50,000 crore a year to mule accounts.",
                    "The biggest fraud wave in history.",
                    "RBI says mule rings are winning."]:
            self.assertFalse(grade(bad, MULE).grounded, bad)

    def test_facts_from_the_draft_pass(self):
        self.assertTrue(grade("Indians lost ₹22,495 crore to cyber fraud in 2025.", MULE).grounded)
        self.assertTrue(grade("After 72 hours, just 12% was left.", MULE).grounded)


class Grader(unittest.TestCase):
    def test_cliches_and_fragments_cost_points(self):
        good = grade("By the median complaint time of 22 hours, only 69% was left.", MULE)
        self.assertLess(grade("Excited to share my latest weekend project!", MULE).total, good.total - 30)
        self.assertLess(grade("With 69%. Speed beats model accuracy here.", MULE).total,
                        grade("Speed beats model accuracy here.", MULE).total)

    def test_length_fit_depends_on_platform(self):
        long = "Indians lost ₹22,495 crore to cyber fraud in 2025. Most of that money did not vanish at once."
        self.assertGreater(grade(long, MULE, "linkedin").parts["length"], grade(long, MULE, "reel").parts["length"])

    def test_drop_cliches_replaces_a_filler_opener_with_a_fact(self):
        f = extract(MULE)
        new = drop_cliches(Hook(f.opener, "your opener"), f)
        self.assertNotIn("excited", new.lower())
        self.assertTrue(grade(new, MULE).grounded)


class Agent(unittest.TestCase):
    def test_every_sample_beats_the_authors_opener_with_grounded_distinct_hooks(self):
        for path in sorted(SAMPLES.glob("*.md")):
            r = run(path.read_text(encoding="utf-8"), writer=overeager(path.name))
            opener = r.grades[(r.facts.opener, "linkedin")].total
            for p, picks in r.picks.items():
                self.assertEqual(len(picks), 3, (path.name, p))
                self.assertEqual(len({h.text for h in picks}), 3)
                self.assertTrue(all(r.g(h, p).grounded for h in picks))
            self.assertGreater(r.g(r.picks["linkedin"][0], "linkedin").total, opener + 30, path.name)
            self.assertLessEqual(r.rounds, MAX_ROUNDS)

    def test_gate_catches_the_simulated_llm_inventions(self):
        data = json.loads((SAMPLES / "overeager-writer.json").read_text(encoding="utf-8"))
        r = run(MULE, writer=overeager("mulenet.md"))
        refused = {h.text for h, _ in r.rejected}
        self.assertIn(data["mulenet.md"][0]["hook"], refused)          # invented ₹50,000 crore
        self.assertNotIn(data["mulenet.md"][1]["hook"], refused)       # true, and a good question
        self.assertTrue(any(h.source == "simulated LLM" for h in r.picks["linkedin"]))


if __name__ == "__main__":
    unittest.main()
