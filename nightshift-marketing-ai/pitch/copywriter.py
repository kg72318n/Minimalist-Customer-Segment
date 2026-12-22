"""AI post writer. The AI drafts; code checks figures and claims and adds the safety line."""
import logging
import re

from pitch.agent import check_draft
from pitch.campaign import CAPTIONS, SAFETY, Post
from pitch.facts import FACTS
from pitch.gaps import _ask, _json
from pitch.numbers import Plan, inr
from pitch.segments import PERSONAS, TARGET

log = logging.getLogger("pitch")
TONES = {"Clear and clinical": "plain, precise, calm", "Warm friend": "warm, understanding, like advice from a friend",
         "Light and witty": "light, a little funny, never silly"}

# Invented authority, invented statistics in words, and made-up personal experience
_FAKE = re.compile(
    r"\b(dermatologists?|experts?|doctors?|studies|research) (see|say|agree|recommend|know|show|find|prove|confirm)s?\b|"
    r"\bmost (skin|irritation|women|people|users|customers)\b|"
    r"\b(i|we)(’ve|'ve| have)? (stopped|tried|used|saw|noticed|switched|love)\b|\bmy (skin|face|routine)\b", re.I)

PROMPT = """You write social media and email copy for NightShift 30+, a skincare night kit.
Reader: {who}. {about}. Problem: {pain}.
Channel: {channel}. Topic: {idea}. Goal: {goal}. Tone: {tone}.

What you may say:
{facts}
- The kit costs {price}, has 3 steps, takes 10 minutes and lasts 8 weeks.
- House style examples: {examples}

Rules: under 60 words for the body. Plain words. No medical claims, no promised results, no false urgency, no invented
figures, reviews or discounts. Do not name rival brands. Do not say a dermatologist approves the kit.
- Speak as the brand to the reader. Never write as a customer, creator or doctor, and never make up their experience or views.
- If the topic is a brief for creators, write the brief: what to film, to be honest about good and bad days, and to label it as an ad.
- No numbered lists. Do not claim what "most" people do.
Match the topic and goal: if the goal is reach, saves or trust, teach first and do not push the sale.

Return only JSON: {{"hook": "<first line, under 10 words>", "body": "<the post>", "cta": "<one short call to action>",
"hashtags": ["#one", "#two", "#three"]}}"""


def _template(post: Post) -> str:
    return f"{post.idea}\n\n{CAPTIONS[1]}\n\nSave this for tonight.\n\n#Retinol #NightRoutine"


def write_post(post: Post, tone: str, plan: Plan, llm=None) -> tuple[str, str]:
    """Returns (post text, 'AI' or 'Template'). The safety line is always added by code."""
    who = PERSONAS[TARGET.name]
    text, via = _template(post), "Template"
    if llm is not None:
        facts = "\n".join(f"- {FACTS[k][0]}" for k in ("product", "customer_problem", "pregnancy"))
        prompt = PROMPT.format(who=TARGET.name, about=who.about, pain=who.pain, channel=post.channel, idea=post.idea,
                               goal=post.goal, tone=TONES[tone], facts=facts, price=inr(plan.price), examples=" / ".join(CAPTIONS))
        request, notes = "Write the post.", ""
        for _ in range(2):
            try:
                data = _json(_ask(llm, prompt, request + notes), "{", "}")
                tags = " ".join(str(t) for t in data["hashtags"][:4])
                parts = [str(data[k]).strip() for k in ("hook", "body", "cta")]
                draft = "\n\n".join([*parts, tags])
                problems = check_draft(draft, prompt) if all(parts) else ["a field is empty"]
                problems += [f"invented claim or experience: {m.group(0)}" for m in _FAKE.finditer(draft)]
                if not problems:
                    text, via = draft, "AI"
                    break
                notes = " Fix these problems from your last try: " + "; ".join(problems)
                log.warning("post rejected: %s", "; ".join(problems))
            except Exception as exc:
                log.warning("post writer failed: %s", type(exc).__name__)
                break
    return f"{text}\n\n{SAFETY}", via
