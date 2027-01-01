"""Ten things consumers now expect from a company that uses AI, with the evidence behind each.

Each expectation has three checks a team can answer honestly (yes / partly / no), and one
"mystery shopper" test to run on your own app, chat or phone line before you answer.
"""
from __future__ import annotations

from dataclasses import dataclass

SALESFORCE = ("Salesforce, State of the AI Connected Customer (15,015 consumers, 18 countries, Jul–Aug 2024)",
              "https://www.salesforce.com/news/stories/ai-customer-research/transparency-key-to-trust-in-ai-agents-v2-2/")
GARTNER = ("Gartner customer service survey (5,728 customers, Dec 2023)",
           "https://www.gartner.com/en/newsroom/press-releases/2024-07-09-gartner-survey-finds-64-percent-of-customers-would-prefer-that-companies-didnt-use-ai-for-customer-service")
ADOBE = ("Adobe Analytics, 2025 US holiday season", "https://news.adobe.com/news/2026/01/adobe-holiday-shopping-season")


@dataclass(frozen=True)
class Expectation:
    key: str
    promise: str          # in the customer's words
    why: str              # the evidence
    source: tuple
    checks: tuple         # three yes/partly/no questions for the company
    shopper_test: str     # try this on your own channels first


EXPECTATIONS = [
    Expectation("tell_me", "Tell me when I'm talking to AI",
                "Nearly 75% of consumers want to know when they're communicating with an AI agent.", SALESFORCE,
                ("Every AI chat, voice and email says it's AI in the first message",
                 "AI-written content (offers, replies) is labelled",
                 "Staff can see and say which answers came from AI"),
                "Open your chat and ask: 'Am I talking to a person?' Is the answer immediate and honest?"),
    Expectation("human", "Get me a person when I need one",
                "Customers' top worry about AI service is that it makes reaching a person harder; 64% would prefer "
                "companies didn't use AI in service, and 53% would consider switching.", GARTNER,
                ("Typing or saying 'agent' reaches a person in one step",
                 "The AI hands over with the full conversation, so I don't start again",
                 "Complaints, bereavement, fraud and vulnerable customers go straight to people"),
                "Say 'I want to speak to a person' three times. Count the steps until you reach one."),
    Expectation("remember", "Don't make me repeat myself",
                "Over a third of consumers would work with an AI agent rather than a person just to avoid repeating themselves.",
                SALESFORCE,
                ("The AI knows my recent orders, tickets and calls across channels",
                 "A case started in chat continues on the phone without re-explaining",
                 "The customer isn't asked for the same ID or detail twice in one journey"),
                "Start in chat, then call. Did the phone agent know what you said in chat?"),
    Expectation("fix_it", "Fix it, don't just talk",
                "30% would choose an AI agent over a person for faster service (37% of Gen Z and millennials): speed only "
                "counts if the problem is solved.", SALESFORCE,
                ("The AI can complete the top 5 requests end to end (refund, reschedule, change plan…)",
                 "Over half of AI conversations end resolved, without a person",
                 "The AI confirms what it did, with a reference number"),
                "Ask the AI to do your most common request (for example, change a delivery date). Did it do it, or send a link?"),
    Expectation("be_right", "Be right, or say you don't know",
                "Wrong answers are among customers' top concerns about AI in service.", GARTNER,
                ("Answers come only from approved content, and cite it",
                 "The AI says 'I don't know' and hands over, instead of guessing",
                 "A fixed test set of real questions is run before every change"),
                "Ask about a policy you just changed, and one you don't have. Is it current? Does it invent one?"),
    Expectation("explain", "Explain decisions about me",
                "44% are more likely to use an AI agent if its logic is clearly explained.", SALESFORCE,
                ("Declines, price changes and flags come with plain-language reasons",
                 "The customer can ask 'why?' and get a specific answer",
                 "There is a simple way to challenge an automated decision"),
                "Get declined or charged a fee, then ask 'why?'. Is the reason specific to you?"),
    Expectation("my_data", "My data, my choice",
                "65% feel companies are reckless with customer data; 72% trust companies less than a year ago.", SALESFORCE,
                ("Customers can see what data the AI uses about them",
                 "Opting out of AI personalisation or training is one click",
                 "The privacy notice says in plain words how AI uses data"),
                "Try to turn off AI personalisation in the app. How many taps? Could you find it at all?"),
    Expectation("not_creepy", "Personal, not creepy",
                "Only a quarter of consumers would share personal data with an AI agent so it can anticipate needs "
                "(about a third of Gen Z and millennials).", SALESFORCE,
                ("Personalisation uses what the customer gave, not guesses about sensitive topics",
                 "Offers say why the customer is seeing them",
                 "Sensitive inferences (health, money trouble, life events) are off by default"),
                "Look at your last three personalised offers. Would a customer know why they got each one?"),
    Expectation("my_agent", "Work with my AI assistant",
                "Generative AI traffic to US retail sites rose 693% in the 2025 holidays; almost a third of Gen Z would be "
                "comfortable with an agent shopping for them.", ADOBE,
                ("Products, prices, stock and policies are readable by AI assistants (structured, public, current)",
                 "A customer's assistant can act with their permission (book, buy, cancel) through a safe route",
                 "You can see and measure traffic and sales that come from AI assistants"),
                "Ask a general AI assistant to compare your product with a rival's. Is your price, stock and return policy right?"),
    Expectation("instant", "Answer now, at any hour",
                "Faster service is the main reason people choose an AI agent over a person.", SALESFORCE,
                ("First response in under a minute, 24/7, in the customer's language",
                 "Waiting times are shown honestly when a person is needed",
                 "The AI works in the channels customers use most (app, WhatsApp, voice)"),
                "Message at 11 pm on a Sunday, in Hindi or Telugu. How long until a useful answer?"),
]
BY_KEY = {e.key: e for e in EXPECTATIONS}

# How much each customer segment cares (1–5). These are my assumptions, anchored where the sources
# split results by group (for example, Gen Z more open to agents and to sharing data). Change them for your market.
SEGMENTS = {
    "ai_native": ("AI-native (Gen Z, young millennials)",
                  {"tell_me": 3, "human": 2, "remember": 4, "fix_it": 5, "be_right": 4, "explain": 3,
                   "my_data": 3, "not_creepy": 3, "my_agent": 5, "instant": 5}),
    "busy": ("Time-poor professionals",
             {"tell_me": 3, "human": 4, "remember": 5, "fix_it": 5, "be_right": 4, "explain": 3,
              "my_data": 3, "not_creepy": 3, "my_agent": 3, "instant": 4}),
    "cautious": ("Cautious customers (55+, first-time digital users)",
                 {"tell_me": 5, "human": 5, "remember": 3, "fix_it": 3, "be_right": 5, "explain": 5,
                  "my_data": 5, "not_creepy": 5, "my_agent": 1, "instant": 2}),
}
