"""Simulate an A/B test of geofenced in-store offers at EV charging stations.

Drivers who arrive at a station are randomised: control gets nothing, treatment
gets a push offer for the store next to the charger. Everything is synthetic.

Hidden in the data are four reasons redemptions are low even though the offer
works for charging visits:
  1. the push fires on arrival, while the driver is busy plugging in,
  2. offers are sent at night when the partner store is closed,
  3. DC fast-charge sessions are too short to walk to a store and back,
  4. at some sites the store is a long walk from the chargers.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

STATIONS = [
    # name, charger type, store walk (m), store open hours
    ("Highway 9 Plaza", "DC", 60, (6, 23)),
    ("Lakeview Mall", "L2", 120, (10, 22)),
    ("Northgate Market", "L2", 40, (7, 22)),
    ("Route 66 Stop", "DC", 350, (6, 22)),
    ("Midtown Garage", "L2", 280, (8, 20)),
    ("Airport Express", "DC", 90, (0, 24)),
]
HOUR_WEIGHT = [1, 1, 1, 1, 1, 2, 3, 5, 6, 6, 6, 7, 8, 7, 6, 6, 7, 8, 8, 7, 6, 4, 3, 2]


@dataclass
class Visit:
    driver: int
    group: str            # control / treatment
    station: str
    charger: str
    walk_m: int
    hour: int
    store_open: bool
    session_min: int
    push_timing: str      # on_arrival / mid_session / none
    delivered: bool = False
    opened: bool = False
    entered_store: bool = False
    redeemed: bool = False
    returned_14d: bool = False


def simulate(n_drivers: int = 12_000, seed: int = 22, push_timing: str = "on_arrival") -> list[Visit]:
    rng = random.Random(seed)
    visits = []
    for d in range(n_drivers):
        group = "treatment" if rng.random() < 0.5 else "control"
        name, charger, walk, (open_h, close_h) = rng.choice(STATIONS)
        hour = rng.choices(range(24), weights=HOUR_WEIGHT)[0]
        session = int(rng.gauss(22, 6) if charger == "DC" else rng.gauss(95, 30))
        session = max(session, 8)
        v = Visit(d, group, name, charger, walk, hour, open_h <= hour < close_h,
                  session, push_timing if group == "treatment" else "none")

        if group == "treatment":
            v.delivered = rng.random() < 0.93          # location permission + push opt-in
            # timing: plugging in, paying, juggling kids, phone in pocket
            p_open = 0.22 if v.push_timing == "on_arrival" else 0.48
            v.opened = v.delivered and rng.random() < p_open
            # time to walk there and back + shop, vs. the session
            spare = session - (2 * walk / 70) - 8
            p_walk = 0.55 if spare > 15 else 0.25 if spare > 5 else 0.06
            if walk > 200:
                p_walk *= 0.45
            v.entered_store = v.opened and rng.random() < p_walk
            v.redeemed = v.entered_store and v.store_open and rng.random() < 0.82

        # the outcome the offer was launched for: do drivers come back to charge here?
        p_return = 0.30
        if group == "treatment" and v.delivered:
            p_return += 0.05                      # brand recall from the push itself
            if v.redeemed:
                p_return += 0.25                  # a good store experience brings them back
        v.returned_14d = rng.random() < p_return
        visits.append(v)
    return visits
