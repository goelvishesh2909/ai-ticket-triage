# AP Invoice Extraction: from "it works on my laptop" to a production-ready LLM endpoint

Hands-on companion for the demo session **"Integrating AI Models into Applications"**
(AI Product Engineering, PGP Applied AI & Agentic Systems).

**Business use case:** the accounts payable (AP) team at a US company receives thousands of vendor invoices
a month as PDFs and scans. We build a FastAPI endpoint that reads an invoice's text and returns a
*structured, validated* record: vendor, EIN, invoice number, dates, PO number, line items and totals in USD.
That record decides **whether money leaves the company**, so it has to be right, or clearly flagged for a human,
every time. That includes the times when the model or the API misbehaves.

```
starter/    <- what you start from: works on the happy path, breaks in production
solution/   <- production-ready: schema, validation, business checks, retries, timeouts, fallback
samples/    <- made-up invoices (clean, math error, new high-value vendor, prompt injection)
```

All vendors, EINs, POs and amounts in this repo are made up.

## Setup (5 minutes)

```bash
git clone https://github.com/goelvishesh2909/ai-ticket-triage.git && cd ai-ticket-triage
python3 -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                      # then paste your Gemini key into .env
```

Get a free Gemini API key at https://aistudio.google.com/apikey (Google account needed, no card).

**No key or no internet?** Set `FAKE_LLM=ok` in `.env`. The app then uses a built-in fake model, so you can do the whole exercise offline.

## Run it

```bash
cd invoices/starter   # or: invoices/solution
uvicorn main:app --reload
```

Open http://127.0.0.1:8000/docs and try `POST /invoices/extract`. Paste the text of a file from `samples/`
into the `text` field, with any `document_id`.

Optional UI (start it from the repo root in a second terminal while the API is running):

```bash
streamlit run invoices/ui.py
```

## Break it on purpose

The `FAKE_LLM` setting in `.env` makes the fake model fail in the same ways real LLM APIs fail in production:

| `FAKE_LLM=`     | Simulates                                                         | Caught by           |
|-----------------|-------------------------------------------------------------------|---------------------|
| `off`           | Calls real Gemini (default)                                       |                     |
| `ok`            | A clean invoice                                                   |                     |
| `malformed`     | JSON wrapped in markdown, with a trailing comma                   | validation + retry  |
| `invalid`       | Valid JSON, wrong types (`"total": "$18,450"`, `18/11/2026`)      | Pydantic schema     |
| `math_mismatch` | Passes the schema, but the total is 18,540 instead of 18,450       | business checks     |
| `swapped_dates` | Due date before the invoice date                                  | business checks     |
| `duplicate`     | An invoice number we already paid                                 | business checks     |
| `timeout`       | The API hangs                                                     | timeout + retry     |
| `rate_limit`    | HTTP 429 Too Many Requests                                        | backoff + fallback  |
| `flaky`         | Fails twice, then succeeds                                        | retries             |

Restart uvicorn after changing `.env`. Run each mode against `starter/`, then against `solution/`.

## Your exercise (in `invoices/starter/main.py`, look for `TODO`)

1. **Contract:** define Pydantic models for the invoice and its line items. Use real types: dates, floats, a `USD` enum, an EIN pattern.
2. **Structured output:** ask Gemini for JSON that matches a schema (`response_schema`).
3. **Validate:** never trust model output. Parse it with Pydantic.
4. **Business checks:** do the lines add up? Does subtotal + tax equal the total? Are the dates sane? Is it a duplicate? Does it match the PO? Is it over $25,000? Any failure goes to a human.
5. **Fail well:** timeout, retries with backoff for 429/5xx, and a `fallback` status instead of a 500 error.

If you get stuck, look at `solution/`.

## Tests

```bash
cd invoices/solution && pytest -q
```

Every test runs on the fake model, so no API key is needed.

## Before / After lab

```bash
streamlit run lab.py
```

Ten invoices, four switches: structured output and validation, business checks, retries, fallback. All off is the prototype; switch them on one at a time and watch wrong payments and crashes go to zero. No API key or server needed. `python lab.py` prints every step.
