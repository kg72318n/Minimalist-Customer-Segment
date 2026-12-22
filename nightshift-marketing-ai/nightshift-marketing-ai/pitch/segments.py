"""Who Minimalist serves today and who it is missing (brief, D2 and D3).

Fit is the brief's judgement, not a measurement. Market sizes are teaching assumptions.
"""
import re
from dataclasses import dataclass

FIT = {3: "Strong", 2: "Partial", 1: "Weak"}


@dataclass(frozen=True)
class Segment:
    name: str
    icon: str
    fit: int
    need: str
    buys: str
    gap: str      # what is missing for them; for served segments, why it works
    message: str  # the line that would speak to them
    target: bool = False

    @property
    def age(self) -> str:
        """Age range from the name; the brief gives none for some segments."""
        found = re.search(r"\d+–\d+$", self.name)
        return f"Age {found.group()}" if found else "No age given"


SEGMENTS = (
    Segment("Students, 18–24", ":material/school:", 3, "Clear breakouts on a budget", "Niacinamide, salicylic acid",
            "Low prices and single actives suit them.", "“Clear skin, clear label.”"),
    Segment("Young professionals, 22–29", ":material/work:", 3, "Even tone, glow before events",
            "Vitamin C, alpha arbutin, sunscreen", "They enjoy choosing their own actives.", "“Know what’s in your glow.”"),
    Segment("Working women, 30–42", ":material/bedtime:", 2, "Early fine lines and dullness, little time",
            "Single retinol or peptide serums, often from several brands",
            "Right actives, but no guided routine.", "“Retinol, without the guesswork.”", target=True),
    Segment("Men, 25–40", ":material/face:", 2, "Oil control, simple steps", "Face wash, gel moisturiser",
            "Range and imagery speak mostly to women.", "“Two steps. Done.”"),
    Segment("Smaller-city buyers (Tier 2–3)", ":material/storefront:", 1, "Trust and low price, bought in shops",
            "Mass brands in local stores", "Minimalist is online-first. HUL’s shops could change this.",
            "“Know exactly what you’re paying for.”"),
)
TARGET = next(s for s in SEGMENTS if s.target)
SERVED = tuple(s for s in SEGMENTS if s.fit == 3)
MISSING = tuple(s for s in SEGMENTS if s.fit < 3)

# City tiers have no single official list; these are common marketing examples.
CITY_TIERS = (
    ("Tier 1", "Biggest metros", "Mumbai, Delhi, Bengaluru, Pune"),
    ("Tier 2", "Large, growing cities", "Jaipur, Indore, Lucknow, Kochi"),
    ("Tier 3", "Smaller cities and towns", "Alwar, Satna"),
)

MARKET = (("All who buy skincare", 13_500), ("Buy online and use actives", 3_400), ("Our 3-year goal", 100))  # ₹ cr

WHY_THEM = (
    (":material/science:", "Minimalist already sells what they need", "Retinol and peptides are in the range today."),
    (":material/help:", "Their problem is clear", "They do not know which bottle goes with which, or when. Some stop after irritation."),
    (":material/bolt:", "Rivals are moving", "Deconstruct and Plum already sell guided routines."),
)

JOURNEY = (
    ("See it", "Instagram reel", "“Which one goes first?!”"),
    ("Trust it", "Dermatologist short, creators aged 30+", "“Mon, Wed, Fri: retinol. Other nights: peptides.”"),
    ("Buy it", "Nykaa page", "“10 minutes, 3 steps, 8 weeks.”"),
    ("Reorder it", "Email and WhatsApp", "“Your week-9 routine”"),
)


@dataclass(frozen=True)
class Persona:
    name: str
    about: str
    quote: str
    pain: str
    wins: str      # what would win them over
    channels: str


# Fictional. Neha comes from the brief; the others are sketched from their segment's row above.
PERSONAS = {
    "Working women, 30–42": Persona(
        "Neha, 34, Pune", "HR manager, two children, 15 minutes for herself at night",
        "I know retinol works. I just don’t know what to use it with, or when.",
        "Layered retinol with an exfoliant, got irritated and stopped",
        "Clear ingredient lists, dermatologist advice, no “miracle” claims",
        "Nykaa, Amazon, 30-second reels, reviews"),
    "Students, 18–24": Persona(
        "Riya, 20, Jaipur", "College student on a monthly allowance", "It has to work and cost less than a night out.",
        "Breakouts, and a tight budget", "Low price, percentage on the label", "Instagram, Nykaa"),
    "Young professionals, 22–29": Persona(
        "Aditi, 26, Bengaluru", "Analyst with a full social calendar", "I like picking my own serums.",
        "Uneven tone before events", "New actives to try, visible glow", "Instagram, quick commerce"),
    "Men, 25–40": Persona(
        "Arjun, 31, Delhi", "Sales manager, often travelling", "Give me two steps, not seven.",
        "Oily skin, and ads that never speak to him", "A short routine with plain packaging", "Amazon, YouTube"),
    "Smaller-city buyers (Tier 2–3)": Persona(
        "Sunita, 38, Indore", "Runs a small shop and buys from stores she knows", "I want to see it before I pay.",
        "Unsure which online brand to trust", "Store presence, a low first price", "Local shops, WhatsApp"),
}


def proposal_section() -> str:
    rows = "\n".join(
        f"| {'**' + s.name + '**' if s.target else s.name} | {FIT[s.fit]} | {s.gap} |" for s in SEGMENTS)
    return f"""## Who you serve, and who you are missing

You serve students and young professionals well. **{TARGET.name}** can already buy the right actives from you but get no
routine, so they are the segment this pilot targets.

| Segment | Fit today | Why |
|---|---|---|
{rows}
"""
