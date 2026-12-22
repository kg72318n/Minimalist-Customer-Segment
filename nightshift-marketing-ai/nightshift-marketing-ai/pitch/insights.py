"""Dashboard data and the words that go with it.

Data is copied from the brief. Sentences are built from the numbers, so a chart and its
text cannot disagree. Reviews and A/B results are practice data.
"""
from math import sqrt

from pitch.facts import AB_TESTS
from pitch.numbers import Pilot, Plan, inr, kits_from_reorder, visitors_per_version

REVIEWS = 200
SENTIMENT = {"Positive": 118, "Neutral": 30, "Negative": 52}  # 59%, 15%, 26%
PRAISE = {"Low price": 34, "Visible results": 31, "Clear ingredient labels": 27, "Light texture": 26}
HAND_CHECK = (17, 20)  # AI tags that matched a person's

# brand, threat to a 30+ kit (1 low, 2 medium, 3 high), how it competes, our answer
RIVALS = (
    ("The Derma Co", 3, "Same actives promise, big ad budget", "Do not outspend them. Win on clear instructions."),
    ("Deconstruct", 3, "Already sells guided 2–3 step routines", "Be specific to 30+ and show which night, not just which step."),
    ("Dot & Key", 2, "Playful tone, younger buyers; ₹529 cr net sales in FY25", "Keep the plain, clinical voice."),
    ("Plum", 2, "Clean beauty with guided routines", "Lead with ingredient percentages."),
    ("Foxtale", 1, "Affordable actives for young buyers", "No response needed for this kit."),
)
THREAT = {1: "Low", 2: "Medium", 3: "High"}
RETINOL_MRP, PEPTIDE_MRP = 599, 699


def pct(part: float, whole: float) -> str:
    return f"{part / whole:.0%}"


def price_rows(plan: Plan) -> list[tuple[str, float]]:
    return [("Two serums alone", RETINOL_MRP + PEPTIDE_MRP), ("Full kit", plan.price)]


def price_text(plan: Plan) -> str:
    singles = RETINOL_MRP + PEPTIDE_MRP
    gap = singles - plan.price
    if gap > 0:
        return (f"The kit costs {inr(gap)} less than its two serums alone at full-size MRP, and it adds a cleanser and a "
                "cream. That is a strong offer, but only smaller bottles or a real discount can explain it. Confirm "
                f"sizes and the {inr(plan.contribution)} contribution per kit before anyone quotes this price.")
    return f"The kit costs {inr(-gap)} more than its two serums alone at MRP, so the cleanser, cream and calendar must justify it."


def ab_result(a: float, b: float, n: int) -> dict:
    """Difference between versions with a 95% interval, for n visitors per version."""
    diff = b - a
    half = 1.96 * sqrt(a * (1 - a) / n + b * (1 - b) / n)
    return {"diff": diff, "low": diff - half, "high": diff + half, "proven": diff - half > 0,
            "needed": visitors_per_version(a, b)}


AB_COPY = {
    AB_TESTS[0][0]: ("“Anti-aging kit”", "“Retinol without the guesswork”", "Lead ads with the confusion, not with ageing."),
    AB_TESTS[1][0]: ("“₹1,080”", "“₹135 a week for 8 weeks”", "Show the weekly price next to the full price, never instead of it."),
    AB_TESTS[2][0]: ("10% discount", "“Your week-9 routine” guide", "Bring customers back with help before you offer a discount."),
}


def reorder_text(pilot: Pilot) -> str:
    """Ties the reorder test to the business case on the Numbers page."""
    best = AB_TESTS[2][2]
    plan = pilot.plan
    profit = Plan(**{**plan.__dict__, "kits_per_customer": kits_from_reorder(best)}).profit
    verb = "make" if profit >= 0 else "lose"
    need = f" The plan needs {pilot.go:.0%}." if pilot.go else ""
    return (f"The better reorder email reached {best:.0%}.{need} If {best:.0%} were the whole reorder rate, year 1 would "
            f"{verb} {inr(abs(profit))}. One email is not the full rate, which is why the pilot measures it.")
