"""What the pitch may say. Everything the agent writes is checked against this file.

Company facts are copied from the capstone brief, which says it checked them in
December 2026. They have not been re-checked here.
"""
from pitch.campaign import channel_table
from pitch.numbers import (CRORE, Pilot, Plan, inr, kits_from_reorder, margin_of_error,
                           visitors_per_version)
from pitch.plays import PLAYS, THEM, Step
from pitch.segments import proposal_section

LABEL = "Student learning project. Not affiliated with Minimalist or HUL."

# topic -> (fact, source, kind)
FACTS: dict[str, tuple[str, str, str]] = {
    "revenue": ("Revenue grew from ₹183.8 cr in FY23 to ₹347.4 cr in FY24, up 89%. Net profit was ₹10.9 cr in FY24; "
                "another outlet reports a loss.", "Inc42", "Public"),
    "ownership": ("HUL bought 90.5% at a ₹2,955 cr pre-money enterprise valuation, announced in January 2025.",
                  "Inc42, HUL press release", "Public"),
    "price_point": ("Most 30 ml face serums are ₹599–699 MRP; Retinol 0.3% is ₹599 and Multi-Peptide is ₹699.",
                    "BigBasket", "Public"),
    "social_proof": ("The Retinol 0.3% serum has about 44,000 ratings at 4.4 stars.", "Nykaa", "Public"),
    "competitors": ("Rivals Deconstruct and Plum already guide shoppers into 2–3 step routines; Minimalist still sells "
                    "mostly single actives. The Derma Co competes on "
                    "actives with heavy performance marketing.", "ClickPost, Entrepreneur India", "Public"),
    "customer_problem": ("In 200 practice reviews, most complaints are about using the serum the wrong way, not about "
                         "the formula.", "Practice review set", "Practice data"),
    "customer_words": ("“Retinol works but I didn’t know I couldn’t use it with my exfoliant.”",
                       "Practice review set", "Practice data"),
    "product": ("NightShift 30+ is a ₹1,080 kit: cleanser, Retinol 0.3% on Mon/Wed/Fri with Multi-Peptide on other "
                "nights, and ceramide cream, plus an 8-week calendar.", "Proposal", "Our idea"),
    "pregnancy": ("Retinoids are generally avoided in pregnancy, and the kit targets women aged 30–42. The box, page and "
                  "calendar need a clear warning, reviewed by a dermatologist.", "Our risk review", "Needs expert review"),
}

AB_TESTS = (  # brief's practice results: (test, version A, version B)
    ("Ad hook, click rate", 0.014, 0.021),
    ("Landing price line, conversion", 0.026, 0.030),
    ("Reorder email, reorder rate", 0.15, 0.18),
)

LAYERING_GUIDE = f"""# Which bottle, which night

*Draft for dermatologist review. Not medical advice. {LABEL}*

| Night | After cleansing | Then |
|---|---|---|
| Mon, Wed, Fri | Retinol 0.3% serum | Ceramide cream |
| Tue, Thu, Sat, Sun | Multi-Peptide serum | Ceramide cream |

**Weeks 1–2:** use retinol on Monday and Friday only. Move to three nights if your skin is calm.

**Do not use retinol on the same night as** an exfoliating acid (glycolic, lactic or salicylic).

**Every morning:** use sunscreen.

**Do not use retinol if** you are pregnant, trying to conceive or breastfeeding, unless your doctor says it is fine.

**If your skin stings, peels or stays red:** stop the retinol and use only the ceramide cream. See a
dermatologist if it does not settle.
"""


def fact_lines() -> str:
    return "\n".join(f"- [{key}] {text} (Source: {src}; {kind})" for key, (text, src, kind) in FACTS.items())


def number_lines(plan: Plan = Plan(), pilot: Pilot | None = None) -> str:
    pilot = pilot or Pilot(plan=plan)
    per_customer = plan.kits_per_customer * plan.contribution - plan.cac
    unit = (f"each customer earns {inr(per_customer)} more than they cost to acquire, before fixed cost" if per_customer >= 0
            else f"each customer loses {inr(-per_customer)}, before fixed cost")
    overall = "makes a profit" if plan.profit > 0 else "makes a loss"
    lines = [
        f"- Verdict: {unit}. After {inr(plan.fixed_cost)} fixed cost, the year-1 plan {overall}",
        f"- Year-1 plan: {plan.kits / 1e5:.1f} lakh kits, {inr(plan.revenue)} revenue, "
        f"{inr(plan.profit)} operating profit (teaching assumptions)",
        f"- Plan assumes {plan.kits_per_customer:g} kits per customer; profit is zero at {plan.zero_profit_kits:.2f}",
        f"- CAC {inr(plan.cac)}; contribution {inr(plan.contribution)} per kit; LTV:CAC {plan.ltv_cac:.1f}",
        f"- Pilot: {pilot.customers:,} customers, 14 weeks, spend cap {inr(pilot.spend_cap)}, "
        f"at most {inr(pilot.net_cost)} net if nobody reorders",
    ]
    if pilot.go and pilot.stop and pilot.stop < pilot.go:
        lines.append(f"- Pilot gates on 8-week reorder rate: go at {pilot.go:.0%} or more, stop below {pilot.stop:.0%}")
    return "\n".join(lines)


def minimalist_steps() -> list[Step]:
    """What Minimalist does if it says yes. The same steps go on the action board."""
    return sorted((s for s in PLAYS["approve_pilot"].steps if s.owner == THEM), key=lambda s: s.days)


def proposal(pilot: Pilot = Pilot()) -> str:
    """The document Minimalist reads. Every figure comes from numbers.py or FACTS."""
    plan = pilot.plan
    low = kits_from_reorder(0.18)
    low_profit = Plan(**{**plan.__dict__, "kits_per_customer": low}).profit
    need = visitors_per_version(*AB_TESTS[1][1:])
    gates = (
        f"| {pilot.go:.0%} or more | **Go:** launch at plan volume |\n"
        f"| {pilot.stop:.0%} to {pilot.go:.0%} | **Fix:** one more 8-week cycle, one change |\n"
        f"| Below {pilot.stop:.0%} | **Stop:** no kit; keep the usage guide |"
        if pilot.go and pilot.stop and pilot.stop < pilot.go
        else "| Any | These inputs lose money at target. Change the plan before a pilot |"
    )
    actions = "\n".join(f"| {i} | {s.title} | {s.why} | Day {s.days} |" for i, s in enumerate(minimalist_steps(), 1))
    return f"""# NightShift 30+: a pilot proposal for Minimalist

*{LABEL}*

**The ask:** approve a {pilot.customers:,}-customer pilot with a spend cap of {inr(pilot.spend_cap)}, and name one owner.
In 14 weeks you will know whether to launch, fix or drop the kit.

## The problem

Minimalist sells trusted single actives and leaves customers to build the routine. {FACTS["customer_problem"][0]}
{FACTS["customer_words"][0]} *(practice data)*

{FACTS["competitors"][0]}

{proposal_section()}
## The offer

A {inr(plan.price)} night kit for women aged 30–42, made from actives you already sell.

1. **Cleanse:** gentle low-pH face wash
2. **Treat:** Retinol 0.3% on Mon/Wed/Fri, Multi-Peptide on the other nights
3. **Seal:** ceramide night cream
4. **In the box:** an 8-week "which bottle, which night" calendar

## Why a pilot and not a launch

The year-1 plan makes {inr(plan.profit)} on {inr(plan.revenue)} revenue, but only if each customer buys
{plan.kits_per_customer:g} kits. Profit is zero at {plan.zero_profit_kits:.2f} kits.

If only 18% of customers reordered each cycle, the best figure in our practice email test, customers would buy
{low:.1f} kits and the same plan would lose {inr(abs(low_profit))}. So we test reorders before you commit to stock.

## The pilot

| 8-week reorder rate | What happens |
|---|---|
{gates}

- **Size:** {pilot.customers:,} customers, which measures the rate to within about ±{margin_of_error(pilot.customers) * 100:.0f} points.
  A result that close to a gate is confirmed with one more cycle before anyone acts on it.
- **Timeline:** 3 weeks to first sale, 8 weeks of use, 3 weeks to reorder and decide.
- **Money:** {inr(pilot.media)} acquisition plus {inr(pilot.setup)} setup. If nobody reorders, you are out {inr(pilot.net_cost)}
  after first-kit sales.

## Risks to settle first

- **Pregnancy:** {FACTS["pregnancy"][0]}
- **Irritation:** start with two retinol nights a week, and make stopping instructions as visible as the offer.
- **Small A/B tests:** 1,000 visitors per version is too few. The landing price test needs about {round(need, -3):,} per version
  to trust a difference of 2.6% against 3.0%.

## What Minimalist should do

| Step | Action | Why | By |
|---|---|---|---|
{actions}

## Launch plan if the pilot passes

Week 1 teaches how to use retinol without irritation. Week 2 sells the kit.

{channel_table()}

## Reply with one letter

- **A:** run the pilot
- **B:** take only the free layering guide
- **C:** no, and tell us why

If we hear nothing, we follow up on days 3, 7 and 14, then stop.

---

Company facts come from public sources (Inc42, HUL, BigBasket, Nykaa, ClickPost) as recorded in December 2026.
Market, cost and pilot setup figures are teaching assumptions. Reviews and A/B results are practice data.
"""
