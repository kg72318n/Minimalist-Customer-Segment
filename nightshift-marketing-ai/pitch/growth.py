"""Growth framework for the Spotnxt assignment: ranked opportunities and profit levers.

Score = impact x evidence / effort. Impact and effort are 1-5 judgements the user can
change. Evidence is counted from the sources listed, so a claim cannot be scored as
well supported without showing its support.
"""
from dataclasses import dataclass, replace

from pitch.insights import PEPTIDE_MRP, RETINOL_MRP
from pitch.numbers import Pilot, Plan, inr

POINTS = {"Public": 2, "Practice": 1, "Assumption": 1}  # evidence points by kind, capped at 5


@dataclass(frozen=True)
class Opportunity:
    name: str
    type: str       # the assignment's six opportunity types
    insight: str
    evidence: tuple[tuple[str, str], ...]  # (kind, text)
    connects: str   # the data points joined to find it
    action: str
    metric: str
    impact: int
    effort: int

    @property
    def evidence_points(self) -> int:
        return min(5, sum(POINTS[kind] for kind, _ in self.evidence))


def score(impact: float, evidence: float, effort: float) -> float:
    return round(impact * evidence / effort, 1)


def opportunities(pilot: Pilot) -> list[Opportunity]:
    plan = pilot.plan
    singles = RETINOL_MRP + PEPTIDE_MRP
    gates = (f"8-week reorder rate: go at {pilot.go:.0%}, stop below {pilot.stop:.0%}"
             if pilot.go and pilot.stop and pilot.stop < pilot.go else "8-week reorder rate")
    return [
        Opportunity(
            "Add a usage guide to existing serums", "Product opportunity",
            "Customers do not need a new formula first. They need to know which bottle, which night.",
            (("Practice", "Most complaints in 200 practice reviews are about using the serum the wrong way."),
             ("Public", "Routine-led brands lower decision effort and raise units per order (ClickPost).")),
            "Review themes + product pages + units per order",
            "Put the free layering guide on the Retinol 0.3% page for 4 weeks.",
            "Units per order, returns and irritation complaints, before and after", 3, 1),
        Opportunity(
            "Turn first orders into reorders", "Revenue growth",
            "The plan lives or dies on the second purchase, not the first.",
            (("Assumption", f"Profit is zero at {plan.zero_profit_kits:.2f} kits per customer; the plan assumes "
                            f"{plan.kits_per_customer:g}."),
             ("Practice", "A helpful week-9 guide beat a 10% discount, 18% against 15%.")),
            "Order dates + product size + email response",
            "Send help at week 7, when the bottle is running out, before any discount.", gates, 5, 2),
        Opportunity(
            "Test a higher kit price", "Pricing gap",
            f"The kit is priced at {inr(plan.price)}, while its two serums alone cost {inr(singles)}.",
            (("Public", f"Retinol 0.3% is {inr(RETINOL_MRP)} and Multi-Peptide is {inr(PEPTIDE_MRP)} (BigBasket)."),),
            "Own prices + rival prices + unit costs + conversion rate",
            "Show two prices to similar visitors, after confirming bottle sizes.",
            "Profit per visitor, not conversion rate alone", 4, 2),
        Opportunity(
            "Launch the 30+ night kit", "Untapped segment",
            "Working women 30–42 can buy the right actives from Minimalist but get no routine.",
            (("Public", "Deconstruct and Plum already guide 2–3 step routines (ClickPost)."),
             ("Practice", "“Too many bottles. Which one goes first?”")),
            "Customer age + basket contents + review text",
            f"Run the {pilot.customers:,}-customer pilot.", "Reorder rate and profit per customer", 5, 4),
        Opportunity(
            "Win over rivals’ confused customers", "Competitor weakness",
            "Rival reviews may show the same confusion. We have not measured it, so this is a lead, not a finding.",
            (("Public", "The Derma Co competes with heavy performance marketing on the same actives."),),
            "Rival reviews + rival products + our review themes",
            "Run 200 public reviews for each of two rivals through the Need Gap Finder.",
            "Share of rival complaints about usage, against ours", 3, 2),
        Opportunity(
            "Reach smaller cities through HUL shops", "Market demand",
            "Tier 2–3 buyers shop in local stores, and HUL already has them.",
            (("Public", "HUL bought 90.5% of Minimalist, and founders name its offline network as the next step."),),
            "Orders by pin code + search interest by city + store list",
            "Trial one low-priced serum in shops in two cities.", "Sales per store per week, and repeat purchases", 3, 5),
    ]


def levers(plan: Plan) -> list[tuple[str, float]]:
    """Extra year-1 profit from a 10% improvement in one input, all else unchanged."""
    changes = {
        "Price up 10%": replace(plan, price=plan.price * 1.1, contribution=plan.contribution + plan.price * 0.1),
        "Kits per customer up 10%": replace(plan, kits_per_customer=plan.kits_per_customer * 1.1),
        "Cost to win a customer down 10%": replace(plan, cac=plan.cac * 0.9),
        "Customers up 10%": replace(plan, customers=round(plan.customers * 1.1)),
        "Fixed cost down 10%": replace(plan, fixed_cost=plan.fixed_cost * 0.9),
    }
    return sorted(((name, p.profit - plan.profit) for name, p in changes.items()), key=lambda r: -r[1])


def price_rise_cushion(plan: Plan) -> float | None:
    """Share of customers a 10% price rise could lose before profit falls below today's."""
    now = plan.kits_per_customer * plan.contribution - plan.cac
    after = plan.kits_per_customer * (plan.contribution + plan.price * 0.1) - plan.cac
    return 1 - now / after if now > 0 else None


DATA = (  # what to collect, where from, what it unlocks
    ("Orders with customer ID, date and product", "Brand’s own store", "Reorder rate, lifetime value, segments"),
    ("Unit cost and stock per product", "Brand finance", "Real profit per order, not just sales"),
    ("Ad spend by campaign and first order", "Ad accounts", "Cost to win a customer, by segment"),
    ("Reviews, own and rival", "Marketplaces", "Unmet needs and rival weaknesses"),
    ("Prices and stock, own and rival", "Marketplaces, weekly", "Pricing gaps"),
    ("Search interest by need and city", "Search tools", "Demand before it shows up in sales"),
)
METRICS = (
    ("Reorder rate at 8 weeks", "Shows whether the product earns its place in a routine"),
    ("Contribution per customer after acquisition cost", "Growth that loses money per customer is not growth"),
    ("Units per order", "Shows whether customers buy a routine or a single bottle"),
    ("Share of complaints about usage", "Falls when guidance works"),
    ("Profit per visitor", "The fair way to judge a price test"),
)
MODELS = (  # system, what it does, start
    ("Review theme tagger", "AI sorts own and rival reviews into fixed themes; people check a sample", "Built: see Need Gap Finder"),
    ("Need gap finder", "Ranks needs that customers raise and no brand serves well", "Built: see Need Gap Finder"),
    ("Reorder predictor", "Flags who is likely to run out or lapse, and when to message", "Needs about a year of orders"),
    ("Price test planner", "Sets test size and picks the price with the best profit per visitor", "Needs site traffic"),
    ("Recommendation agent", "Drafts the next action with its evidence; a person approves it", "Built: see Handle a reply"),
)
STEPS = (
    ("Weeks 1–2", "Connect", "Join orders, costs, ads and reviews."),
    ("Weeks 3–4", "Find", "Score opportunities and show the evidence."),
    ("Weeks 5–12", "Test", "Run the top one or two with a go / stop number."),
    ("Every quarter", "Prove", "Report profit gained and re-rank the list."),
)
