"""Run one tap end to end and record every hop, message and millisecond."""
from __future__ import annotations

import random
from dataclasses import dataclass, field

from .actors import Card, Issuer, Network, Terminal


@dataclass
class Hop:
    frm: str
    to: str
    what: str
    ms: int


@dataclass
class TapResult:
    title: str
    amount: int
    code: str
    text: str
    hops: list[Hop] = field(default_factory=list)
    iso: dict = field(default_factory=dict)
    checks: list = field(default_factory=list)

    @property
    def total_ms(self) -> int:
        return sum(h.ms for h in self.hops)


def mask(pan: str) -> str:
    return pan[:6] + "******" + pan[-4:]


def tap(title: str, amount: int, card: Card, term: Terminal, net: Network, issuer: Issuer,
        rng: random.Random, pin_entered: bool = False, replay_of: dict | None = None) -> TapResult:
    r = TapResult(title, amount, "", "")
    lat = lambda lo, hi: rng.randint(lo, hi)
    start = term.start(amount, card, rng, pin_entered)
    r.hops.append(Hop("Card", "Terminal", "NFC: select app, read token, chip signs amount + counter (ARQC)", lat(120, 200)))
    if start["cvm"] == "PIN_REQUIRED":
        r.code, r.text = "--", "Above the ₹5,000 no-PIN limit: terminal asks for PIN before going online"
        r.hops.append(Hop("Terminal", "Customer", "Prompt: enter PIN", 0))
        return r
    chip = replay_of or start["chip"]
    r.iso = {"MTI": "0100 (authorisation request)", "DE2 PAN": mask(card.dpan) + " (token)",
             "DE3 Processing code": "000000 (purchase)", "DE4 Amount": f"{amount:012d}",
             "DE11 STAN": f"{start['stan']:06d}", "DE22 Entry mode": "071 (contactless chip)",
             "DE41 Terminal": term.tid, "DE18 MCC": term.mcc,
             "DE55 Chip data": f"ARQC={chip['arqc']} ATC={chip['atc']:04X} UN={chip['un']}",
             "CVM": start["cvm"]}
    r.hops.append(Hop("Terminal", "Acquirer", "ISO 8583 0100 over TLS", lat(25, 60)))
    r.hops.append(Hop("Acquirer", "Network", "Route by BIN; acquirer adds merchant ID", lat(15, 40)))
    fpan = net.detokenise(card.dpan)
    r.hops.append(Hop("Network", "Network", "Token vault: token → real card number", lat(5, 15)))

    if not issuer.online:
        r.hops.append(Hop("Network", "Issuer", "No response within timeout", 400))
        if amount <= net.stip_limit:
            r.code, r.text = "00", "Approved by network stand-in (STIP); issuer updated later"
        else:
            r.code, r.text = "91", "Issuer unavailable"
        r.hops.append(Hop("Network", "Acquirer", f"0110 response, DE39={r.code}", lat(15, 40)))
    else:
        r.hops.append(Hop("Network", "Issuer", "0100 with real PAN", lat(20, 50)))
        res = issuer.authorise(fpan, card.dpan, amount, chip)
        r.hops.append(Hop("Issuer", "Issuer", "HSM verifies cryptogram; risk + limit checks", lat(40, 120)))
        r.code, r.text, r.checks = res["code"], res["text"], res["checks"]
        r.hops.append(Hop("Issuer", "Network", f"0110 response, DE39={r.code}", lat(20, 50)))
        r.hops.append(Hop("Network", "Acquirer", "Re-tokenise, forward", lat(10, 30)))
    r.hops.append(Hop("Acquirer", "Terminal", "Approved / declined", lat(25, 60)))
    return r


def money_split(amount: int, mdr=0.0190, interchange=0.0150, network_fee=0.0015) -> list[tuple[str, int]]:
    """Who gets what when the money settles (T+1). Illustrative rates for a consumer credit card."""
    mdr_amt = round(amount * mdr)
    ic = round(amount * interchange)
    nf = round(amount * network_fee)
    return [("Merchant receives", amount - mdr_amt), ("Issuer (interchange)", ic),
            ("Network (scheme fee)", nf), ("Acquirer (margin)", mdr_amt - ic - nf)]


def run_scenarios(seed: int = 4) -> list[TapResult]:
    rng = random.Random(seed)
    key = b"demo-card-key-never-leaves-the-chip"
    card = Card(fpan="4111110000004242", dpan="4895370012345678", key=key)
    issuer = Issuer("Demo Bank", {card.fpan: key}, {card.fpan: 50_000_00})
    net = Network({card.dpan: card.fpan})
    cafe = Terminal("Cafe Udupi", "5814")
    store = Terminal("Electronics Hub", "5732", tid="T0077")
    out = [tap("Coffee, tap and go", 450_00, card, cafe, net, issuer, rng)]
    captured = out[0]
    out.append(tap("Headphones, over the no-PIN limit", 6_500_00, card, store, net, issuer, rng))
    out.append(tap("Headphones, PIN entered", 6_500_00, card, store, net, issuer, rng, pin_entered=True))
    first_chip = {"atc": 1, "un": captured.iso["DE55 Chip data"].split("UN=")[1],
                  "arqc": captured.iso["DE55 Chip data"].split("ARQC=")[1].split()[0]}
    out.append(tap("Fraudster replays the coffee cryptogram", 450_00, card, cafe, net, issuer, rng,
                   replay_of=first_chip))
    out.append(tap("TV, more than the available credit", 60_000_00, card, store, net, issuer, rng, pin_entered=True))
    issuer.online = False
    out.append(tap("Issuer down: snack under stand-in limit", 180_00, card, cafe, net, issuer, rng))
    return out
