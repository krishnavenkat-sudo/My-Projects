"""The model: one IT-services firm, three pricing models, any adoption path.

Everything is yearly, in constant prices, USD millions unless a name says otherwise.

* Work is measured in hours of today's work. Each service line starts with
  revenue / rate hours and grows with client demand.
* Agents take a share of each line's work: exposure x adoption(t).
* What happens to revenue depends on how the firm is paid:
    - "tm":      time and materials. Revenue = human hours x rate, so every
                 hour an agent does is an hour nobody bills. The client keeps
                 all the saving.
    - "outcome": fixed price per unit of work. The firm passes part of the
                 saving to the client and keeps the rest, but pays for compute.
    - "pivot":   outcome pricing plus a new line selling the deployment and
                 verification of the clients' agents ("the world's verifier").
* Cheaper work raises demand a little (price elasticity), so volume falls by
  less than the work automated.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field, replace
from pathlib import Path

MODELS = {
    "tm": "Headcount x rate (today)",
    "outcome": "Outcome pricing",
    "pivot": "Outcome + verifier pivot",
}

DATA = Path(__file__).resolve().parent.parent / "data" / "firm.json"


@dataclass(frozen=True)
class Line:
    name: str
    share: float
    rate_usd: float
    exposure: float


@dataclass(frozen=True)
class Scenario:
    key: str
    name: str
    adoption_by_horizon: float
    midpoint: float


@dataclass(frozen=True)
class Firm:
    base_year: int
    horizon_year: int
    base_revenue_musd: float
    billable_hours_per_fte: float
    billable_share_of_headcount: float
    people_cost_ratio: float
    sga_ratio: float
    pre_ai_volume_growth: float
    demand_elasticity: float
    outcome_pass_through: float
    agent_cost_per_hour_usd: float
    agent_cost_decline_per_year: float
    verify_capture: float
    verify_rate_usd: float
    verify_cost_ratio: float
    verify_ramp_years: float
    reskill_cost_per_head_usd: float
    priced_in_growth: float
    service_lines: tuple[Line, ...] = field(default_factory=tuple)
    scenarios: tuple[Scenario, ...] = field(default_factory=tuple)

    @property
    def years(self) -> list[int]:
        return list(range(self.base_year, self.horizon_year + 1))

    @property
    def weighted_exposure(self) -> float:
        """Share of today's hours that agents could do at full adoption."""
        hours = [self.base_revenue_musd * l.share / l.rate_usd for l in self.service_lines]
        return sum(h * l.exposure for h, l in zip(hours, self.service_lines)) / sum(hours)

    def scenario(self, key: str) -> Scenario:
        for s in self.scenarios:
            if s.key == key:
                return s
        raise KeyError(key)


def load(path: Path | str = DATA) -> Firm:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    raw.pop("_note", None)
    raw["service_lines"] = tuple(Line(**l) for l in raw["service_lines"])
    raw["scenarios"] = tuple(Scenario(**s) for s in raw["scenarios"])
    firm = Firm(**raw)
    total = sum(l.share for l in firm.service_lines)
    if abs(total - 1) > 1e-6:
        raise ValueError(f"service line shares sum to {total:.3f}, not 1")
    return firm


def adoption(firm: Firm, scen: Scenario, year: int) -> float:
    """S-curve scaled so it is ~0 in the base year and hits the target at the horizon."""
    def s(y: float) -> float:
        return 1 / (1 + math.exp(-1.6 * (y - scen.midpoint)))

    lo, hi = s(firm.base_year), s(firm.horizon_year)
    return scen.adoption_by_horizon * max(0.0, (s(year) - lo) / (hi - lo))


@dataclass
class Year:
    year: int
    revenue: float = 0.0
    core_revenue: float = 0.0
    verify_revenue: float = 0.0
    people_cost: float = 0.0
    compute_cost: float = 0.0
    sga: float = 0.0
    reskill_cost: float = 0.0
    headcount: float = 0.0          # people, not millions
    verifiers: float = 0.0
    work_automated: float = 0.0     # share of all hours done by agents

    @property
    def op_profit(self) -> float:
        return self.revenue - self.people_cost - self.compute_cost - self.sga - self.reskill_cost

    @property
    def margin(self) -> float:
        return self.op_profit / self.revenue if self.revenue else 0.0

    @property
    def revenue_per_head_kusd(self) -> float:
        return self.revenue * 1000 / self.headcount if self.headcount else 0.0


def run(firm: Firm, scen: Scenario, model: str) -> list[Year]:
    if model not in MODELS:
        raise KeyError(model)
    out: list[Year] = []
    prev_verifiers = 0.0
    for t, year in enumerate(firm.years):
        A = adoption(firm, scen, year)
        agent_cost_hr = firm.agent_cost_per_hour_usd * (1 - firm.agent_cost_decline_per_year) ** t
        y = Year(year)
        human_hours = automated_hours = automated_value = 0.0
        for line in firm.service_lines:
            a = line.exposure * A
            saving = a if model == "tm" else firm.outcome_pass_through * a
            volume = (1 + firm.pre_ai_volume_growth) ** t * (1 / (1 - saving)) ** firm.demand_elasticity
            hours = firm.base_revenue_musd * line.share / line.rate_usd * volume   # millions of hours
            h_human, h_agent = hours * (1 - a), hours * a
            if model == "tm":
                rev = h_human * line.rate_usd
            else:
                rev = hours * line.rate_usd * (1 - saving)
            y.core_revenue += rev
            y.people_cost += h_human * line.rate_usd * firm.people_cost_ratio
            human_hours += h_human
            automated_hours += h_agent
            automated_value += h_agent * line.rate_usd
            if model != "tm":
                y.compute_cost += h_agent * agent_cost_hr
        y.work_automated = automated_hours / (human_hours + automated_hours)
        if model == "pivot":
            ramp = min(1.0, t / firm.verify_ramp_years)
            y.verify_revenue = firm.verify_capture * ramp * automated_value
            y.people_cost += y.verify_revenue * firm.verify_cost_ratio
            y.verifiers = y.verify_revenue / (firm.verify_rate_usd * firm.billable_hours_per_fte) * 1e6
            new = max(0.0, y.verifiers - prev_verifiers)
            y.reskill_cost = new * firm.reskill_cost_per_head_usd / 1e6
            prev_verifiers = y.verifiers
        y.revenue = y.core_revenue + y.verify_revenue
        y.sga = firm.base_revenue_musd * firm.sga_ratio * (1 + 0.03) ** t
        billable = human_hours * 1e6 / firm.billable_hours_per_fte + y.verifiers
        y.headcount = billable / firm.billable_share_of_headcount
        out.append(y)
    return out


def no_ai_headcount(firm: Firm, years_from_base: int) -> float:
    """Headcount the firm would have had at pre-AI growth, for the "jobs never posted" gap."""
    base = run(firm, Scenario("none", "No AI", 0.0, 2029.0), "tm")
    return base[years_from_base].headcount


def cagr(path: list[Year]) -> float:
    n = len(path) - 1
    return (path[-1].revenue / path[0].revenue) ** (1 / n) - 1


def break_even_adoption(firm: Firm, model: str, midpoint: float | None = None, steps: int = 400) -> float | None:
    """Highest adoption-by-horizon at which revenue still grows at the priced-in rate.

    Returns None if even zero adoption misses the hurdle, 1.0 if full adoption clears it.
    """
    mid = midpoint if midpoint is not None else firm.scenario("messy").midpoint
    best = None
    for i in range(steps + 1):
        A = i / steps
        scen = Scenario("sweep", "sweep", A, mid)
        if cagr(run(firm, scen, model)) >= firm.priced_in_growth:
            best = A
        else:
            break
    return best


def sweep(firm: Firm, model: str, points: int = 21, midpoint: float | None = None) -> list[tuple[float, float]]:
    """(share of all work automated by the horizon, revenue CAGR) along adoption 0..1."""
    mid = midpoint if midpoint is not None else firm.scenario("messy").midpoint
    rows = []
    for i in range(points):
        A = i / (points - 1)
        path = run(firm, Scenario("sweep", "sweep", A, mid), model)
        rows.append((path[-1].work_automated, cagr(path)))
    return rows


SENSITIVITY = [
    # (field, label, low, high)
    ("demand_elasticity", "Demand response to cheaper work", 0.0, 0.6),
    ("outcome_pass_through", "Share of savings given to clients", 0.8, 0.4),
    ("verify_capture", "Verification fees, share of automated value", 0.10, 0.30),
    ("pre_ai_volume_growth", "Pre-AI demand growth", 0.05, 0.11),
    ("agent_cost_per_hour_usd", "Agent compute cost per hour", 6.0, 0.5),
]


def sensitivity(firm: Firm, scen: Scenario, model: str = "pivot") -> list[tuple[str, float, float, float]]:
    """Horizon-year operating profit for low/high of each assumption, widest swing first."""
    def profit(f: Firm) -> float:
        return run(f, scen, model)[-1].op_profit

    base = profit(firm)
    rows = []
    for fld, label, lo, hi in SENSITIVITY:
        r_lo = profit(replace(firm, **{fld: lo}))
        r_hi = profit(replace(firm, **{fld: hi}))
        rows.append((f"{label} ({_fmt(fld, lo)} to {_fmt(fld, hi)})", r_lo, r_hi, base))
    exp_lo = replace(firm, service_lines=tuple(replace(l, exposure=l.exposure * 0.7) for l in firm.service_lines))
    exp_hi = replace(firm, service_lines=tuple(replace(l, exposure=min(1.0, l.exposure * 1.3)) for l in firm.service_lines))
    rows.append(("Task exposure to agents (-30% to +30%)",
                 profit(exp_lo), profit(exp_hi), base))
    rows.sort(key=lambda r: -abs(r[2] - r[1]))
    return rows


def _fmt(fld: str, v: float) -> str:
    if fld == "agent_cost_per_hour_usd":
        return f"${v:g}"
    if fld == "demand_elasticity":
        return f"{v:g}"
    return f"{v:.0%}"
