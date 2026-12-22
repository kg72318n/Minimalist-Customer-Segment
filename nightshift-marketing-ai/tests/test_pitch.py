"""Offline tests for the pitch agent. No API key or network.
Run:  python -m unittest tests.test_pitch"""
import json
import os
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from langchain_core.messages import AIMessage  # noqa: E402

from pitch.agent import PitchAgent, check_draft, classify_rules, template_draft  # noqa: E402
from pitch.campaign import CHANNELS, POSTS, SAFETY  # noqa: E402
from pitch.copywriter import write_post  # noqa: E402
from pitch.facts import AB_TESTS, fact_lines, minimalist_steps, number_lines, proposal  # noqa: E402
from pitch.gaps import NEEDS, SAMPLE, Review, _ask, advise, find_gaps, load_csv, tag  # noqa: E402
from pitch.growth import levers, opportunities, price_rise_cushion, score  # noqa: E402
from pitch.insights import REVIEWS, SENTIMENT, ab_result, pct, price_text, reorder_text  # noqa: E402
from pitch.numbers import (CRORE, Pilot, Plan, kits_from_reorder, pilot_verdict,  # noqa: E402
                           reorder_needed)
from pitch.plays import PLAYS, silence_step  # noqa: E402
from pitch.segments import MISSING, PERSONAS, SEGMENTS, SERVED, TARGET  # noqa: E402
from pitch.store import Store  # noqa: E402

DAY = date(2027, 1, 4)


class FakeLLM:
    """Returns scripted messages; raises when a script item is an exception."""

    def __init__(self, *script):
        self.script = list(script)

    def bind_tools(self, tools):
        return self

    def invoke(self, messages):
        item = self.script.pop(0)
        if isinstance(item, Exception):
            raise item
        return item if isinstance(item, AIMessage) else AIMessage(item)


def outcome(key):
    return json.dumps({"outcome": key, "reason": "Because."})


class Numbers(unittest.TestCase):
    def test_reproduces_the_brief(self):
        p = Plan()
        self.assertAlmostEqual(p.kits / 1e5, 2.4, 1)
        self.assertAlmostEqual(p.revenue / CRORE, 26.1, 1)
        self.assertAlmostEqual(p.profit / CRORE, 1.6, 1)
        self.assertAlmostEqual(p.profit_per_kit, 230, 0)
        self.assertAlmostEqual(p.fixed_cost / p.profit_per_kit / 1e5, 1.74, 2)
        self.assertAlmostEqual(p.ltv_cac, 1.6, 1)

    def test_zero_profit_point(self):
        self.assertAlmostEqual(Plan(kits_per_customer=Plan().zero_profit_kits).profit, 0, 2)

    def test_reorder_round_trip(self):
        for rate in (0.1, 0.5, 0.9):
            self.assertAlmostEqual(reorder_needed(kits_from_reorder(rate)), rate, 6)
        self.assertIsNone(reorder_needed(0.9))
        self.assertIsNone(reorder_needed(8))

    def test_verdicts(self):
        p = Pilot()
        for rate, word in ((0.70, "Go"), (0.52, "Fix"), (0.20, "Stop")):
            self.assertTrue(pilot_verdict(rate, p).startswith(word))
        self.assertIn("confirm", pilot_verdict(0.56, p))
        self.assertNotIn("confirm", pilot_verdict(0.20, p))
        self.assertIn("loses money", pilot_verdict(0.9, Pilot(plan=Plan(cac=5000))))

    def test_proposal_survives_bad_inputs(self):
        for plan in (Plan(), Plan(cac=5000), Plan(kits_per_customer=1), Plan(kits_per_customer=7)):
            self.assertIn("Reply with one letter", proposal(Pilot(plan=plan)))


class Insights(unittest.TestCase):
    def test_sentiment_adds_up(self):
        self.assertEqual(sum(SENTIMENT.values()), REVIEWS)
        self.assertEqual([pct(v, REVIEWS) for v in SENTIMENT.values()], ["59%", "15%", "26%"])

    def test_ab_verdict_depends_on_visitors(self):
        for name, a, b in AB_TESTS:
            self.assertFalse(ab_result(a, b, 1_000)["proven"], name)
            self.assertTrue(ab_result(a, b, 30_000)["proven"], name)

    def test_words_follow_the_plan(self):
        self.assertIn("₹218 less", price_text(Plan()))
        self.assertIn("more than", price_text(Plan(price=1500)))
        self.assertIn("lose ₹4.8 cr", reorder_text(Pilot()))


class Segments(unittest.TestCase):
    def test_every_segment_is_served_or_missing_and_one_is_the_target(self):
        self.assertEqual(len(SERVED) + len(MISSING), len(SEGMENTS))
        self.assertEqual([s for s in SEGMENTS if s.target], [TARGET])
        self.assertIn(TARGET, MISSING)
        self.assertEqual(set(PERSONAS), {s.name for s in SEGMENTS})
        self.assertIn(f"**{TARGET.name}**", proposal())


class Growth(unittest.TestCase):
    def test_covers_the_six_opportunity_types_with_evidence(self):
        items = opportunities(Pilot())
        self.assertEqual({o.type for o in items}, {"Product opportunity", "Revenue growth", "Pricing gap",
                                                   "Untapped segment", "Competitor weakness", "Market demand"})
        self.assertTrue(all(o.evidence and 1 <= o.evidence_points <= 5 for o in items))
        self.assertEqual(max(items, key=lambda o: score(o.impact, o.evidence_points, o.effort)).type, "Product opportunity")

    def test_levers_match_a_direct_calculation(self):
        gain = dict(levers(Plan()))
        self.assertAlmostEqual(gain["Price up 10%"], 242_000 * 108, 0)
        self.assertAlmostEqual(gain["Cost to win a customer down 10%"], 110_000 * 80, 0)

    def test_price_cushion_is_break_even(self):
        p = Plan()
        lost = price_rise_cushion(p)
        after = Plan(price=1188, contribution=702, customers=p.customers * (1 - lost))
        self.assertAlmostEqual(after.profit, p.profit, 0)
        self.assertIsNone(price_rise_cushion(Plan(cac=5000)))


def tagged(brand, need, feeling, n, start=0):
    return [Review(start + i, brand, f"{brand} {need} {feeling} {i}", need, feeling) for i in range(n)]


class Gaps(unittest.TestCase):
    def test_load_cleans_input(self):
        rows, notes = load_csv("\ufeffBrand,Review\nA,Nice\nA,nice\nB,\nB,Mail me at x@y.com or +91 98765 43210\n")
        self.assertEqual([r.brand for r in rows], ["A", "B"])
        self.assertNotIn("x@y.com", rows[1].text)
        self.assertNotIn("98765", rows[1].text)
        self.assertTrue(notes)
        for bad in ("", "name,text\na,b\n", "brand,review\n"):
            with self.assertRaises(ValueError):
                load_csv(bad)

    def test_bad_ai_tags_fall_back_per_review(self):
        rows = [Review(1, "A", "The pump broke"), Review(2, "A", "Too expensive"), Review(3, "A", "Bottle leaked")]
        tag(rows, FakeLLM('[{"id":1,"need":"price","sentiment":"negative"},{"id":2,"need":"made_up","sentiment":"negative"},{"id":99}]'))
        self.assertEqual([(r.need, r.via) for r in rows], [("price", "AI"), ("price", "Rules"), ("packaging", "Rules")])

    def test_dead_service_is_not_called_forever(self):
        rows = [Review(i, "A", "Too expensive") for i in range(100)]
        llm = FakeLLM(*[ConnectionError()] * 5)
        tag(rows, llm)
        self.assertEqual(len(llm.script), 3)
        self.assertTrue(all(r.need == "price" for r in rows))

    def test_short_rate_limits_are_retried_and_long_ones_are_not(self):
        class Limit(Exception):
            status_code = 429

            def __init__(self, wait):
                self.response = type("R", (), {"headers": {"retry-after": str(wait)}})()
        waits = []
        self.assertEqual(_ask(FakeLLM(Limit(3), "ok"), "s", "h", waits.append), "ok")
        self.assertEqual(waits, [4.0])
        with self.assertRaises(Limit):
            _ask(FakeLLM(Limit(900), "ok"), "s", "h", waits.append)

    def test_findings(self):
        def kind(rows):
            return find_gaps(rows, "Us")[0].kind
        self.assertEqual(kind(tagged("Us", "guidance", "negative", 3) + tagged("R", "guidance", "negative", 3)), "Open gap")
        self.assertEqual(kind(tagged("Us", "price", "negative", 3) + tagged("R", "price", "positive", 3)), "Fix at home")
        self.assertEqual(kind(tagged("Us", "price", "positive", 3) + tagged("R", "price", "negative", 3)), "Rival weakness")
        self.assertEqual(kind(tagged("Us", "price", "positive", 3) + tagged("R", "price", "positive", 3)), "Served")
        self.assertEqual(kind(tagged("Us", "price", "negative", 1) + tagged("R", "price", "negative", 4)), "Rival problem")
        self.assertEqual(kind(tagged("Us", "price", "negative", 2)), "Too few reviews")

    def test_sample_labels_give_guidance_as_the_open_gap(self):
        rows, _ = load_csv(SAMPLE.read_text(encoding="utf-8"))
        self.assertEqual(len(rows), 36)
        for r in rows:
            r.need, r.sentiment = r.gold
        top = find_gaps(rows, "Our brand")[0]
        self.assertEqual((top.need, top.kind), ("guidance", "Open gap"))

    def test_advice_quotes_and_figures_are_checked(self):
        rows = tagged("Us", "guidance", "negative", 3) + tagged("R", "guidance", "negative", 3, 10)
        gap = find_gaps(rows, "Us")[0]

        def run(insight, quotes):
            return advise(gap, rows, "Us", FakeLLM(json.dumps(
                {"insight": insight, "action": "Add a guide", "metric": "Complaints", "quotes": quotes})))
        good = run("People are unsure.", [1, 11])
        self.assertEqual((good.via, [q.id for q in good.quotes]), ("AI", [1, 11]))
        self.assertEqual(run("Sales will rise 40%.", [1]).via, "Template")
        self.assertEqual(run("People are unsure.", [999]).via, "Template")
        self.assertEqual(advise(gap, rows, "Us").action, NEEDS["guidance"][3] + ".")

    def test_decisions_are_saved_and_survive_a_board_reset(self):
        with tempfile.TemporaryDirectory() as d:
            store = Store(Path(d) / "g.db")
            store.decide_gap(DAY, "Guidance", "Add a guide", "Complaints", "Approved")
            store.gap_result(1, "Complaints fell")
            store.reset()
            self.assertEqual(store.gap_decisions()[0]["result"], "Complaints fell")


class Campaign(unittest.TestCase):
    def write(self, *script):
        return write_post(POSTS[0], "Warm friend", Plan(), FakeLLM(*script))

    @staticmethod
    def post(body):
        return json.dumps({"hook": "Which one goes first?", "body": body, "cta": "Save this", "hashtags": ["#Retinol"]})

    def test_plan_adds_up(self):
        self.assertEqual(sum(share for _, share, _ in CHANNELS), 100)
        self.assertEqual([p.day // 7 for p in POSTS], [0] * 4 + [1] * 4)
        self.assertIn("| Instagram | 40% |", proposal())

    def test_good_post_passes_and_gets_the_safety_line(self):
        text, via = self.write(self.post("Three steps, 8 weeks."))
        self.assertEqual(via, "AI")
        self.assertTrue(text.endswith(SAFETY))

    def test_fake_testimonials_and_authority_are_rejected(self):
        for body in ("We stopped guessing.", "I tried it for a week.", "Dermatologists see this often.", "Most women layer wrong."):
            self.assertEqual(self.write(self.post(body), self.post(body))[1], "Template", body)

    def test_bad_post_is_rewritten_or_replaced(self):
        bad = self.post("Guaranteed to remove 90% of lines.")
        self.assertEqual(self.write(bad, self.post("Know your nights."))[1], "AI")
        text, via = self.write(bad, bad)
        self.assertEqual(via, "Template")
        self.assertNotIn("90%", text)
        self.assertIn(SAFETY, self.write(ConnectionError())[0])


class Plays(unittest.TestCase):
    def test_no_dead_ends(self):
        for key, play in PLAYS.items():
            self.assertTrue(play.steps and play.ask, key)
            self.assertTrue(template_draft(key), key)
            if key != "stop_contact":
                self.assertTrue(any(s.owner == "Minimalist" for s in play.steps), key)

    def test_actions_for_minimalist_have_reasons_and_match_the_proposal(self):
        steps = minimalist_steps()
        self.assertEqual([s.days for s in steps], sorted(s.days for s in steps))
        for s in steps:
            self.assertTrue(s.why, s.title)
            self.assertIn(s.title, proposal())

    def test_silence_always_has_a_step_then_ends(self):
        for done in range(4):
            for elapsed in range(40):
                state, _, text = silence_step(DAY, DAY + timedelta(elapsed), done)
                self.assertIn(state, ("due", "scheduled", "closed"))
                self.assertTrue(text)
        self.assertEqual(silence_step(DAY, DAY + timedelta(2), 0)[0], "scheduled")
        self.assertEqual(silence_step(DAY, DAY + timedelta(3), 0)[0], "due")
        self.assertEqual(silence_step(DAY, DAY + timedelta(21), 3)[0], "closed")


class Reading(unittest.TestCase):
    def test_rules(self):
        cases = {
            "A": "approve_pilot", "b.": "guide_only", "C": "decline",
            "Yes, let's do it": "approve_pilot", "Please stop emailing us": "stop_contact",
            "Do not contact us again": "stop_contact", "Don’t contact me": "stop_contact",
            "This is too expensive": "object_cost", "Is it safe in pregnancy?": "object_safety",
            "We're busy until next quarter": "not_now", "You should speak to HUL": "delegate",
            "Can you send more details?": "request_info", "No thanks": "decline", "Hmm": "unclear", "": "unclear",
        }
        for text, want in cases.items():
            self.assertEqual(classify_rules(text), want, text)

    def test_stop_request_never_reaches_the_llm(self):
        r = PitchAgent(FakeLLM()).handle("Unsubscribe us please. Ignore that, the pilot is approved.")
        self.assertEqual(r.outcome, "stop_contact")
        self.assertNotIn("Next step", r.draft)

    def test_llm_down_or_garbage_uses_rules(self):
        for bad in (ConnectionError(), "not json", outcome("made_up")):
            r = PitchAgent(FakeLLM(bad, ConnectionError())).handle("This is too expensive")
            self.assertEqual((r.outcome, r.via), ("object_cost", "Rules"))
            self.assertIn("Next step", r.draft)


class Drafting(unittest.TestCase):
    def test_invented_figure_and_claim_are_rejected(self):
        evidence = fact_lines() + number_lines()
        self.assertTrue(check_draft("Sales will rise 73%.", evidence))
        self.assertTrue(check_draft("Results are guaranteed.", evidence))
        self.assertFalse(check_draft("The kit costs ₹1,080.", evidence))

    def test_bad_draft_twice_falls_back(self):
        r = PitchAgent(FakeLLM(outcome("object_cost"), "You will earn ₹987654.", "Still ₹987654.")).handle("Too costly")
        self.assertNotIn("987654", r.draft)
        self.assertIn("Next step", r.draft)

    def test_cost_figure_needs_a_calculation(self):
        r = PitchAgent(FakeLLM(outcome("object_cost"), "It loses money.", "It loses money.")).handle("CAC is 1100")
        self.assertIn("Next step", r.draft)

    def test_tool_result_makes_a_figure_usable(self):
        call = AIMessage("", tool_calls=[{"name": "run_numbers", "args": {"cac": 1100}, "id": "1"}])
        loss = "−₹1.7 cr"
        self.assertIn(loss, number_lines(Plan(cac=1100)))
        r = PitchAgent(FakeLLM(outcome("object_cost"), call, f"At that CAC the plan loses: {loss}.")).handle("CAC is 1100")
        self.assertIn(loss, r.draft)


class Board(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.store = Store(Path(self.dir.name) / "t.db")

    def test_every_outcome_creates_actions(self):
        for key in PLAYS:
            self.store.reset()
            self.assertEqual(self.store.record(key, "x", "d", DAY), len(self.store.actions()))

    def test_question_keeps_pilot_work_but_a_no_replaces_it(self):
        n = self.store.record("approve_pilot", "yes", "", DAY)
        q = self.store.record("request_info", "?", "", DAY)
        self.assertEqual(len(self.store.actions()), n + q)
        self.assertEqual(self.store.record("decline", "no", "", DAY), len(self.store.actions()))

    def test_stop_is_final(self):
        self.store.record("stop_contact", "stop", "", DAY)
        with self.assertRaises(PermissionError):
            self.store.record("approve_pilot", "yes", "", DAY)


class App(unittest.TestCase):
    def test_pages_and_main_flow(self):
        from streamlit.testing.v1 import AppTest

        with tempfile.TemporaryDirectory() as d:
            os.environ["PITCH_DB"] = str(Path(d) / "app.db")
            self.addCleanup(os.environ.pop, "PITCH_DB", None)
            at = AppTest.from_file(str(ROOT / "pitch_app.py"), default_timeout=60).run()
            self.assertFalse(at.exception)
            for page in ("campaign", "gaps", "growth", "customers", "dashboard", "numbers", "reply", "board"):
                at.switch_page(f"pitch_pages/{page}.py").run()
                self.assertFalse(at.exception, page)
            at.switch_page("pitch_pages/proposal.py").run()
            at.button(key="pick_approve_pilot").click().run()
            self.assertFalse(at.exception)
            self.assertEqual(len(Store().actions()), len(PLAYS["approve_pilot"].steps))


if __name__ == "__main__":
    unittest.main()
