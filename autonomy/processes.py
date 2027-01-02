"""Nine enterprise processes with synthetic pilot results. Costs in ₹; change them for your company."""
from .model import Process as P

PROCESSES = [
    P("ap", "Invoice matching (accounts payable)", 12000, 6, 600, .02, 4000, 4, 60000, 400, 388, True),
    P("email", "Customer email triage and reply", 30000, 5, 400, .04, 300, 3, 80000, 500, 470, False),
    P("kyc", "KYC document check", 8000, 12, 500, .01, 25000, 8, 100000, 300, 291, True),
    P("it", "IT helpdesk: access and password resets", 6000, 8, 700, .01, 500, 2, 30000, 200, 198, False),
    P("sales", "Sales account research briefs", 1500, 30, 900, .05, 800, 25, 40000, 80, 74, False),
    P("nda", "NDA clause review", 400, 45, 2500, .02, 200000, 40, 150000, 60, 57, True),
    P("expense", "Expense report audit", 20000, 4, 500, .03, 1500, 2.5, 50000, 600, 582, False),
    P("l10n", "Marketing copy localisation", 900, 40, 800, .03, 2000, 30, 60000, 50, 48, False),
    P("board", "Board-pack preparation", 10, 480, 1500, .02, 100000, 300, 80000, 8, 7, True),
]
BY_KEY = {p.key: p for p in PROCESSES}
