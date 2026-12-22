"""The two-week launch campaign (brief, D6 and D7)."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Post:
    day: int  # days after the start Monday
    channel: str
    idea: str
    goal: str
    measure: str


POSTS = (
    Post(0, "Instagram reel", "3 retinol mistakes women 30+ make", "Reach", "Views to the end"),
    Post(2, "Instagram carousel", "Which actives you can and can’t layer", "Saves", "Saves per view"),
    Post(4, "YouTube Short", "Dermatologist explains the retinol nights rule", "Trust", "Watch time"),
    Post(5, "Email", "Your 10-minute night routine: a free guide", "Sign-ups", "Sign-ups per visitor"),
    Post(7, "Instagram reel", "Kit unboxing, steps 1-2-3", "Launch", "Clicks to the kit page"),
    Post(8, "Nykaa listing and banner", "Launch price and kit page", "Sales", "Orders per visitor"),
    Post(10, "Creator posts", "Brief for three creators aged 30+: keep an honest first-week diary", "Trust and sales", "Orders per creator"),
    Post(12, "Email and WhatsApp", "Week 1 done? Here’s week 2", "Repeat use", "Replies and opens"),
)

CHANNELS = (  # name, share of budget in %, job
    ("Instagram", 40, "Reach and first purchase"),
    ("Nykaa", 25, "Purchase"),
    ("Micro-creators aged 30+", 20, "Trust"),
    ("Email and WhatsApp", 10, "Reorder"),
    ("Google search", 5, "Catch “retinol routine” searches"),
)

CAPTIONS = (
    "Retinol works. Guessing doesn’t. NightShift 30+ tells you which bottle, which night. 🌙 #MinimalistNightShift",
    "Mon, Wed, Fri: retinol. Other nights: peptides. Every night: ceramides. That’s the whole plan.",
    "Built for skin that’s 30+ and a schedule that’s full. 10 minutes, 3 steps, 8 weeks.",
)

REEL = (
    ("0–3 s", "Hook", "A woman holds up five bottles.", "“Which one goes first?!”"),
    ("3–12 s", "Problem", "Quick cuts of an irritated cheek and a crowded shelf.", "“Guessing gets irritating.”"),
    ("12–24 s", "Answer", "She opens the box and shows bottles 1, 2, 3 and the calendar.", "“Which bottle, which night.”"),
    ("24–30 s", "Call to action", "The kit on a bedside table.", "“8 weeks, ₹{price}. Link in bio.”"),
)

IMAGE_PROMPTS = (
    ("Product shot", "White matte skincare box with three numbered bottles, navy accent, soft studio light, plain grey background, minimalist style."),
    ("Bedside flat lay", "Three serum bottles labelled 1, 2, 3 on a bedside table, warm lamp light, phone and reading glasses nearby, 10 pm mood."),
    ("Night routine", "Indian woman in her mid-30s in a cotton kurta applying serum at a bathroom mirror at night, calm and natural, no heavy makeup."),
    ("Calendar close-up", "Open box lid showing a printed weekly calendar with Mon/Wed/Fri marked “Retinol”, clean typography."),
    ("Three steps", "Step 1 cleanse, step 2 treat, step 3 seal, three icons in a row, white background, navy accents."),
    ("Story frame", "Instagram story, before-bed checklist with three ticks, a skincare box in the corner, text space at the top."),
)

SAFETY = "Do not use retinol if you are pregnant, trying to conceive or breastfeeding. Use sunscreen every morning."


def channel_table() -> str:
    return "| Channel | Budget | Job |\n|---|---|---|\n" + "\n".join(f"| {n} | {s}% | {j} |" for n, s, j in CHANNELS)
