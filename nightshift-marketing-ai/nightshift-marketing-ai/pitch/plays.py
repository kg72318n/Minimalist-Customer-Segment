"""The decision engine: every possible reply, silence included, maps to a next step.

Nobody can force a company to act. What code can guarantee is that no reply is a dead
end: each outcome has named actions with an owner, a due date and a "done when", and a
smaller ask than the one just refused. The exception is a request to stop: that ends
outreach, permanently.
"""
from dataclasses import dataclass
from datetime import date, timedelta

US, THEM = "Pitch team", "Minimalist"


@dataclass(frozen=True)
class Step:
    title: str
    owner: str
    days: int  # due this many days after the reply
    done_when: str
    why: str = ""


@dataclass(frozen=True)
class Play:
    label: str
    meaning: str  # also what the LLM classifier reads
    ask: str      # the one thing Minimalist is asked to do next
    steps: tuple[Step, ...]
    status: str   # active | waiting | closed


PLAYS: dict[str, Play] = {
    "approve_pilot": Play(
        "Yes to the pilot", "They agree to run the pilot or test.",
        "Name one pilot owner and approve the spend cap.",
        (
            Step("Name one pilot owner and approve the spend cap", THEM, 3, "Owner's name and cap are in writing",
                 "One person can decide quickly"),
            Step("Share the real repeat-purchase rate and cost per kit", THEM, 7, "90-day repeat rate and unit cost received",
                 "Replaces our two biggest assumptions"),
            Step("Get the guide, formula and claims reviewed, including the pregnancy warning", THEM, 14, "Written regulatory sign-off",
                 "Retinol is generally avoided in pregnancy"),
            Step("Deliver the calendar, landing page copy and reorder messages", US, 10, "Files accepted by the pilot owner"),
            Step("Put the usage guide on the Retinol 0.3% page", THEM, 21, "Guide is live",
                 "Cheapest fix for the most common complaint"),
            Step("Sell the first pilot kit", THEM, 21, "First order is shipped", "Starts the 8-week reorder clock"),
            Step("Hold the go / fix / stop meeting", THEM, 98, "One of the three verdicts is recorded",
                 "The reorder rate decides, not opinion"),
            Step("If the verdict is go, test two kit prices", THEM, 112, "Profit per visitor compared",
                 "The kit costs less than its two serums alone"),
        ), "active"),
    "approve_launch": Play(
        "Yes to a full launch", "They want to skip the pilot and launch the full kit now.",
        "Release stock in two batches, with the second tied to the reorder rate.",
        (
            Step("Name a launch owner", THEM, 3, "Owner's name is in writing"),
            Step("Get formula and claims review, including the pregnancy warning", THEM, 14, "Written regulatory sign-off"),
            Step("Split stock into two batches; release the second only on a passed reorder gate", THEM, 10, "Gate is written into the stock order"),
            Step("Deliver the two-week launch calendar and creative briefs", US, 10, "Files accepted by the launch owner"),
        ), "active"),
    "request_info": Play(
        "Wants more information", "They ask a question or want data, proof, a deck or a call before deciding.",
        "Take a 20-minute call to go through the answer.",
        (
            Step("Send a one-page answer to the exact question", US, 2, "Answer sent, with sources"),
            Step("Pick a 20-minute slot to decide on the pilot", THEM, 5, "Meeting is booked"),
        ), "active"),
    "object_cost": Play(
        "Cost or return concern", "They object to budget, price, margin, ROI, CAC or profitability.",
        "Run the ₹0-stock test: bundle existing serums with a printed calendar for 200 customers.",
        (
            Step("Send the business case with their own margin and CAC filled in", US, 3, "Recalculated case sent"),
            Step("Confirm real contribution per kit and CAC", THEM, 7, "Two numbers received"),
            Step("Approve a 200-customer test using existing products", THEM, 10, "Yes or no in writing"),
        ), "active"),
    "object_safety": Play(
        "Safety or claims concern", "They object about irritation, retinol safety, pregnancy, regulation or claims.",
        "Have one dermatologist review the calendar and warnings.",
        (
            Step("Send the draft calendar, warnings and claims list", US, 2, "Draft sent"),
            Step("Have a dermatologist and regulatory lead mark up the draft", THEM, 14, "Marked-up draft returned"),
            Step("Remove or reword every claim they reject", US, 17, "Clean version accepted"),
        ), "active"),
    "object_brand": Play(
        "Brand or range fit concern", "They say it does not fit the brand, conflicts with single actives, or cannibalises serums.",
        "Test the calendar as a free guide on the Retinol 0.3% page, with no new product.",
        (
            Step("Send a version with no new name: the same serums plus a usage calendar", US, 3, "Alternative sent"),
            Step("Run the guide on one product page for 4 weeks", THEM, 14, "Guide is live"),
            Step("Compare multi-product orders before and after", THEM, 45, "Comparison shared"),
        ), "active"),
    "delegate": Play(
        "Needs someone else", "They are not the right person, must ask HUL or a manager, or pass it to a colleague.",
        "Name the person who can decide.",
        (
            Step("Name the decision owner and forward the one-page summary", THEM, 3, "Name received"),
            Step("Rewrite the summary for that person's goal", US, 4, "New summary sent"),
        ), "active"),
    "not_now": Play(
        "Not now", "They are interested but the timing, priorities or quarter is wrong.",
        "Pick the date to look at it again.",
        (
            Step("Pick a review date", THEM, 7, "Date is in the calendar"),
            Step("Put the usage guide on the Retinol 0.3% page in the meantime", THEM, 30, "Guide is live, or declined"),
            Step("Send one update with fresh review data", US, 60, "Update sent"),
        ), "waiting"),
    "guide_only": Play(
        "Free guide only", "They want only the free layering guide or usage calendar, not the kit or pilot.",
        "Put the guide on the Retinol 0.3% page and measure it for 4 weeks.",
        (
            Step("Hand over the layering guide", US, 2, "Guide sent"),
            Step("Have a dermatologist check the guide", THEM, 14, "Approved text returned"),
            Step("Publish it on the Retinol 0.3% page", THEM, 21, "Guide is live"),
            Step("Compare returns, complaints and multi-product orders, then revisit the pilot", THEM, 49, "Comparison shared"),
        ), "active"),
    "decline": Play(
        "No", "They reject the proposal outright without asking for contact to stop.",
        "Use the free layering guide. No kit, no contract.",
        (
            Step("Thank them and hand over the layering guide for free", US, 2, "Guide sent"),
            Step("Decide whether to add the guide to the Retinol 0.3% page", THEM, 14, "Yes or no recorded"),
            Step("Record the reason for the no and close the pitch", US, 3, "Reason is logged"),
        ), "closed"),
    "stop_contact": Play(
        "Asked us to stop", "They ask not to be contacted again, to unsubscribe, or to be left alone.",
        "Nothing. Outreach ends here.",
        (Step("Confirm that all outreach has stopped", US, 0, "No further messages are scheduled"),), "closed"),
    "unclear": Play(
        "Unclear reply", "The reply does not show a decision or fits nothing else.",
        "Reply with one letter: A (pilot), B (free guide only) or C (no).",
        (
            Step("Ask one A/B/C question", US, 1, "Question sent"),
            Step("Reply A, B or C", THEM, 5, "Letter received"),
        ), "active"),
}

# Silence: (days since the pitch was sent, what we send). Three messages, then we stop.
FOLLOW_UPS = (
    (3, "One number: year-1 profit is gone if kits per customer fall about 11% below plan. Ask for their current repeat rate."),
    (7, "Attach the free layering guide. Ask who owns the retinol product page."),
    (14, "Last message: reply A (pilot), B (free guide only) or C (no)."),
)
SILENCE_CLOSE_DAY = 21


def due(reply_day: date, step: Step) -> date:
    return reply_day + timedelta(days=step.days)


def silence_step(sent: date, today: date, done: int) -> tuple[str, date, str]:
    """Next step when nobody has replied, given how many follow-ups went out.

    Returns (state, date, text); state is 'due', 'scheduled' or 'closed'.
    """
    if done >= len(FOLLOW_UPS):
        close = sent + timedelta(days=SILENCE_CLOSE_DAY)
        text = "Close the pitch and leave the free guide with them. Do not send a fourth follow-up."
        return ("closed" if today >= close else "scheduled", close, text)
    day, text = FOLLOW_UPS[done]
    when = sent + timedelta(days=day)
    return ("due" if today >= when else "scheduled", when, text)
