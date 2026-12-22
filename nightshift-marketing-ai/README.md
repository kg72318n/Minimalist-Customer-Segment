# NightShift 30+: an AI marketing app

An AI app that reads customer reviews, finds a need nobody meets well, and turns it into a campaign and a
dated action plan. The example brand is the Indian skincare company Minimalist. The example product is
NightShift 30+, a three-step night kit for women aged 30–42.

**Student learning project. Not affiliated with Minimalist or HUL.** The sample reviews are made up, the
personas are fictional, and the profit figures are teaching assumptions. Built with help from AI coding tools.

## How it works

```
Reviews (CSV) → AI tags each one → code counts and ranks the gaps
             → AI drafts a recommendation → code checks it → a person approves
```

**AI reads and writes. Code counts and checks. A person decides.** The app never sends or publishes anything.

## Pages

| Page | What it shows |
|---|---|
| Proposal | Summary with graphs, then seven dated actions |
| Customers | Which segments are served and which are missing |
| Numbers | Profit, and the reorder rate the plan needs |
| Need Gap Finder | Upload reviews; AI tags them and code ranks unmet needs |
| Growth | Ranked opportunities and profit levers |
| Dashboard | Review sentiment, competitors and A/B tests |
| Campaign | Two-week calendar, budget and an AI post writer |
| Handle a reply | AI reads a reply and drafts an answer |
| Action board | Dated tasks from each decision |

## Run it

1. Install Python 3.11 and the packages:
   ```
   pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env` and add your own key from [console.groq.com](https://console.groq.com).
   Without a key the app still runs, using keyword rules and standard text.
3. Start it:
   ```
   streamlit run pitch_app.py
   ```

To use your own reviews, upload a CSV with the columns `brand` and `review` on the Need Gap Finder page.
Review text is sent to Groq for tagging, so leave out customer names.

## Tests

```
python -m unittest tests.test_pitch
```

## Limits

- The checks catch untraceable figures and known banned claims, not every wrong sentence. Read each draft.
- Skincare claims need a dermatologist's review before use.
- The list of needs is written for skincare. Change `NEEDS` in `pitch/gaps.py` for other products.

Built with Python, Streamlit, Altair, SQLite, LangChain and a Qwen model on Groq.
