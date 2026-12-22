"""Business case for NightShift 30+. Pure arithmetic: the LLM never calculates.

Defaults are the brief's teaching assumptions. `contribution` (594) and `fixed_cost`
(4 cr) are not stated in the brief; they are the values that reproduce its stated
results (230 per kit, 26.1 cr revenue, 1.6 cr profit, 1.74 lakh break-even kits).
"""
from dataclasses import dataclass
from math import ceil

CRORE = 1e7
LAKH = 1e5
CYCLES = 7  # a kit lasts 8 weeks: day 0 plus six reorders fit in 52 weeks


@dataclass(frozen=True)
class Plan:
    price: float = 1080
    contribution: float = 594       # per kit, before acquisition cost
    cac: float = 800                # per customer
    kits_per_customer: float = 2.2  # in year 1
    customers: int = 110_000
    fixed_cost: float = 4 * CRORE

    @property
    def kits(self) -> float:
        return self.customers * self.kits_per_customer

    @property
    def revenue(self) -> float:
        return self.kits * self.price

    @property
    def profit(self) -> float:
        return self.kits * self.contribution - self.customers * self.cac - self.fixed_cost

    @property
    def profit_per_kit(self) -> float:
        """After acquisition cost, before fixed cost."""
        return self.contribution - self.cac / self.kits_per_customer

    @property
    def ltv_cac(self) -> float:
        return self.kits_per_customer * self.contribution / self.cac

    @property
    def zero_profit_kits(self) -> float:
        """Kits per customer at which year-1 operating profit is zero."""
        return (self.fixed_cost / self.customers + self.cac) / self.contribution


def kits_from_reorder(rate: float) -> float:
    """Year-1 kits per customer if the same share reorders every 8 weeks."""
    return sum(rate**i for i in range(CYCLES))


def reorder_needed(kits: float) -> float | None:
    """Inverse of kits_from_reorder; None if no rate from 0 to 1 gets there."""
    if not 1 <= kits <= CYCLES:
        return None
    lo, hi = 0.0, 1.0
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if kits_from_reorder(mid) < kits else (lo, mid)
    return hi


def margin_of_error(n: int, rate: float = 0.5) -> float:
    """95% margin of error on a rate measured on n customers."""
    return 1.96 * (rate * (1 - rate) / n) ** 0.5


def visitors_per_version(a: float, b: float) -> int:
    """Visitors each A/B version needs (95% confidence, 80% power)."""
    return ceil((1.96 + 0.8416) ** 2 * (a * (1 - a) + b * (1 - b)) / (a - b) ** 2)


@dataclass(frozen=True)
class Pilot:
    """A pilot small enough to approve and large enough to settle the reorder question."""

    customers: int = 1000
    setup: float = 4 * LAKH  # our assumption: calendar print, page, support, analysis
    plan: Plan = Plan()

    @property
    def media(self) -> float:
        return self.customers * self.plan.cac

    @property
    def spend_cap(self) -> float:
        return self.media + self.setup

    @property
    def net_cost(self) -> float:
        """Worst case: nobody reorders, only first kits are sold."""
        return self.spend_cap - self.customers * self.plan.contribution

    @property
    def go(self) -> float | None:
        return reorder_needed(self.plan.kits_per_customer)

    @property
    def stop(self) -> float | None:
        return reorder_needed(self.plan.zero_profit_kits)


def pilot_verdict(rate: float, pilot: Pilot) -> str:
    if pilot.go is None or pilot.stop is None or pilot.stop >= pilot.go:
        return "The plan loses money even at its target, so no pilot result supports a launch."
    if rate >= pilot.go:
        verdict = "Go: launch the kit at plan volume."
    elif rate >= pilot.stop:
        verdict = "Fix: run one more 8-week cycle and change one thing in the reorder journey."
    else:
        verdict = "Stop: do not launch the kit. Keep the usage guide on the single serums."
    margin = margin_of_error(pilot.customers)
    if min(abs(rate - pilot.go), abs(rate - pilot.stop)) < margin:
        verdict += f" This is within ±{margin * 100:.0f} points of a gate, so confirm it with one more cycle first."
    return verdict


def inr(value: float) -> str:
    sign, v = ("−" if value < 0 else ""), abs(value)
    if v >= CRORE:
        return f"{sign}₹{v / CRORE:.1f} cr"
    if v >= LAKH:
        return f"{sign}₹{v / LAKH:.1f} lakh"
    return f"{sign}₹{v:,.0f}"
