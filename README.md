# Production-ready LLM calls: two hands-on examples

> **Students: start with [STUDENT_GUIDE.md](STUDENT_GUIDE.md).** It takes you from clone to a working AI app, step by step.

Companion repo for the demo session **"Integrating AI Models into Applications"**
(AI Product Engineering, PGP Applied AI & Agentic Systems).

Both examples teach the same lesson, at two levels of difficulty:
the model is an unreliable third-party API, so you **define a contract, validate every response, and fail safely**.

| Folder | Use case | What it adds |
|---|---|---|
| [`triage/`](triage/README.md) | Support ticket triage: category, priority, sentiment, suggested reply | Schema, validation, retries, timeouts, fallback. A good first exercise |
| [`invoices/`](invoices/README.md) | Accounts payable invoice extraction for a US company: vendor, EIN, PO, line items, totals in USD | Everything above, **plus business checks**: totals that don't add up, bad dates, duplicates, PO mismatch, approval limits |

Each folder has a `starter/` (the prototype that breaks in production), a `solution/`, a fake model
for practising offline, a Streamlit UI and tests.

## Setup (once, for both)

```bash
git clone https://github.com/goelvishesh2909/ai-ticket-triage.git && cd ai-ticket-triage
python3 -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                      # then paste your Gemini key into .env
```

Get a free Gemini API key at https://aistudio.google.com/apikey (Google account needed, no card).
No key or no internet? Set `FAKE_LLM=ok` in `.env` and everything runs offline.

Check everything works with `python check_setup.py --live`, then follow the README in the folder you're working in.

All vendors, EINs, POs and amounts in this repo are made up.
