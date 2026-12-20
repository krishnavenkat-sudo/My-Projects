import unittest

from copilot.assistant import Copilot
from copilot.guardrails import redact, route, ungrounded_numbers


class GuardrailTest(unittest.TestCase):
    def test_redacts_valid_card_but_not_random_digits(self):
        text, found = redact("card 4111 1111 1111 1111 and order 1234567890123")
        self.assertIn("[CARD]", text)
        self.assertEqual(found, ["CARD"])

    def test_redacts_phone_email_and_otp(self):
        text, found = redact("my otp is 482913, mail a@b.com or call 9876543210")
        self.assertNotIn("482913", text)
        self.assertNotIn("9876543210", text)
        self.assertEqual(set(found), {"SECRET", "EMAIL", "PHONE"})

    def test_routes_safety_before_answering(self):
        self.assertEqual(route("the caller wants my OTP, should I share it"), "security_warning")
        self.assertEqual(route("my card was stolen"), "urgent_fraud")
        self.assertEqual(route("what is my available limit right now"), "needs_authentication")
        self.assertEqual(route("should I buy crypto"), "out_of_scope")
        self.assertEqual(route("what is the annual fee"), "answer")

    def test_flags_numbers_not_in_sources(self):
        self.assertEqual(ungrounded_numbers("The fee is ₹999 [fees-annual]", ["annual fee of ₹999"]), [])
        self.assertEqual(ungrounded_numbers("The fee is ₹499", ["annual fee of ₹999"]), ["₹499"])


class PipelineTest(unittest.TestCase):
    def setUp(self):
        self.bot = Copilot(use_llm=False)

    def test_grounded_answer_with_valid_citation(self):
        r = self.bot.respond("What is the annual fee and how do I get it waived?")
        self.assertEqual(r.route, "answer")
        self.assertIn("fees-annual", r.citations)
        self.assertIn("999", r.answer)

    def test_unknown_question_escalates(self):
        self.assertEqual(self.bot.respond("Can I get a metal card made of gold?").route, "escalate")

    def test_hallucinated_number_fails_closed(self):
        self.bot._offline = lambda q, hits: "The annual fee is ₹499. [fees-annual]"
        r = self.bot.respond("What is the annual fee?")
        self.assertEqual(r.route, "escalate")
        self.assertEqual(r.checks["ungrounded_numbers"], ["₹499"])

    def test_pii_never_reaches_the_model(self):
        r = self.bot.respond("Do points expire? my email is venk@example.com")
        self.assertNotIn("example.com", r.sent_to_model)

    def test_without_guardrails_pii_reaches_model(self):
        naive = Copilot(guardrails=False, use_llm=False)
        self.assertIn("example.com", naive.respond("Do points expire? my email is venk@example.com").sent_to_model)


if __name__ == "__main__":
    unittest.main()
