"""The five parties in a card tap, simplified but faithful in shape.

Crypto here is a teaching stand-in (HMAC-SHA256), not the real EMV algorithms.
Every number, card and key is fake.
"""
from __future__ import annotations

import hashlib
import hmac
import random
from dataclasses import dataclass, field

CONTACTLESS_NO_PIN_LIMIT = 5000_00   # India: tap without PIN up to ₹5,000 (paise)


def mac(key: bytes, *parts) -> str:
    return hmac.new(key, "|".join(map(str, parts)).encode(), hashlib.sha256).hexdigest()[:16].upper()


@dataclass
class Card:
    """The chip. It never reveals its key; it signs each transaction with a counter."""
    fpan: str                    # real card number, lives only at the issuer and network vault
    dpan: str                    # device/token number the phone or card presents
    key: bytes
    atc: int = 0                 # application transaction counter: goes up on every tap

    def generate_ac(self, amount: int, unpredictable_number: str) -> dict:
        self.atc += 1
        return {"atc": self.atc, "un": unpredictable_number,
                "arqc": mac(self.key, self.dpan, amount, self.atc, unpredictable_number)}


@dataclass
class Terminal:
    merchant: str
    mcc: str
    tid: str = "T0042"
    stan: int = 100

    def start(self, amount: int, card: Card, rng: random.Random, pin_entered: bool = False) -> dict:
        un = f"{rng.getrandbits(32):08X}"                  # fresh randomness so cryptograms can't be reused
        cvm = "NO_CVM" if amount <= CONTACTLESS_NO_PIN_LIMIT else ("ONLINE_PIN" if pin_entered else "PIN_REQUIRED")
        self.stan += 1
        return {"amount": amount, "un": un, "cvm": cvm, "stan": self.stan,
                "chip": card.generate_ac(amount, un) if cvm != "PIN_REQUIRED" else None}


@dataclass
class Issuer:
    name: str
    keys: dict                                           # fpan -> card key (in an HSM in real life)
    available: dict                                      # fpan -> available credit (paise)
    last_atc: dict = field(default_factory=dict)
    online: bool = True

    def authorise(self, fpan: str, dpan: str, amount: int, chip: dict) -> dict:
        checks = []
        expected = mac(self.keys[fpan], dpan, amount, chip["atc"], chip["un"])
        ok_crypto = hmac.compare_digest(expected, chip["arqc"])
        checks.append(("Cryptogram (ARQC) valid", ok_crypto))
        fresh = chip["atc"] > self.last_atc.get(fpan, 0)
        checks.append(("Counter (ATC) moved forward: not a replay", fresh))
        funds = self.available[fpan] >= amount
        checks.append(("Available credit ≥ amount", funds))
        if not ok_crypto or not fresh:
            return {"code": "05", "text": "Do not honour (card authentication failed)", "checks": checks}
        if not funds:
            return {"code": "51", "text": "Insufficient funds", "checks": checks}
        self.last_atc[fpan] = chip["atc"]
        self.available[fpan] -= amount
        return {"code": "00", "text": "Approved", "auth_code": f"{random.Random(amount).randint(0, 999999):06d}",
                "arpc": mac(self.keys[fpan], chip["arqc"], "00"), "checks": checks}


@dataclass
class Network:
    """Routes by BIN, swaps the token for the real card number, and can stand in for an issuer."""
    vault: dict                                          # dpan -> fpan
    stip_limit: int = 2000_00                            # stand-in approves up to ₹2,000 if the issuer is down

    def detokenise(self, dpan: str) -> str:
        return self.vault[dpan]
