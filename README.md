# Support triage with Claude

Reads a customer-support email and, in one Claude API call, returns:

- **category** (billing, bug, account access, how-to, feature request, cancellation, spam)
- **urgency** (low, normal, high) and **sentiment**
- a one-line **summary** for the support lead
- **needs_human**: true for refunds, angry customers and anything a reply can't fix
- a **draft reply** that follows the company's support policy

The company here, "Notewise", and all 12 test emails are made up.

## Why it's built this way

- **A schema, not free text.** The answer is a Pydantic model passed to the SDK's structured outputs, so every result has the same fields and can go straight into a helpdesk, a sheet or a Slack message.
- **Policy in one place.** Refund rules, reset steps and tone live in the system prompt, so every ticket is judged the same way and the policy can change without touching code.
- **Humans stay in charge of money.** The model never promises a refund; it flags those for a person.
- **Measured, not assumed.** `evaluate.py` runs 12 hand-labelled tickets and reports how often the category, urgency and hand-off match the labels, with every draft reply in `results.md` for a human to read.
- **Cheap.** Sorting an email is simple, so it runs at low effort; a declined request is retried on a fallback model automatically.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...

python triage.py "Subject: Charged twice\n\nI was billed two times this month."
python evaluate.py        # scores all 12 test tickets, writes results.md
pytest                    # checks the plumbing without calling the API
```

## Results

Run on 8 Dec 2026 with Claude against the 12 labelled tickets (full table and every draft reply in [results.md](results.md)):

| Field | Matches the label |
| --- | --- |
| Category | 12 of 12 (100%) |
| Urgency | 11 of 12 (92%) |
| Needs a person | 11 of 12 (92%) |

The two misses, and what they say:
- **t08** (a yearly plan bought by mistake, refund asked): marked high urgency, labelled normal. A judgement call; the label could be argued either way.
- **t12** (how to export a notebook as one PDF): sent to a person, labelled not needed. The model was cautious because the feature may not exist; a line in the policy about unknown features would settle it.

Run it yourself from the Actions tab (Evaluate), with your own key in the `ANTHROPIC_API_KEY` secret.

## How I built it with AI

I wrote the spec (categories, policy rules, what must go to a person, how to measure it) and built it with Claude Code. Tests use a stand-in client, so the logic is checked without spending API credit.

## Next

An n8n version of the same flow: new email in Gmail, triage with this prompt, add a row to Google Sheets and save the draft reply in Gmail for a person to send.
