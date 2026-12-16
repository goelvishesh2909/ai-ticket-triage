# AI Ticket Triage: from "it works on my laptop" to a production-ready LLM endpoint

Hands-on companion for the demo session **"Integrating AI Models into Applications"**
(AI Product Engineering, PGP Applied AI & Agentic Systems).

**Business use case:** a support team gets hundreds of tickets a day. We build a FastAPI endpoint that reads a
ticket and returns a *structured* triage: category, priority, sentiment, a one-line summary and a suggested reply.
Downstream systems (routing, SLAs, dashboards) depend on that output, so it has to be **valid every time**,
even when the model or the API misbehaves.

```
starter/    <- what you start from: works on the happy path, breaks in production
solution/   <- the production-ready version (schema, validation, retries, timeouts, fallback)
```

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
cd triage/starter   # or: triage/solution
uvicorn main:app --reload
```

Open http://127.0.0.1:8000/docs and try `POST /triage` with:

```json
{"ticket_id": "T-1001", "customer_tier": "enterprise",
 "text": "Our payment run failed twice today and 40 vendors were not paid. This is the second time this month. Fix it NOW."}
```

Optional UI (start it in a second terminal while the API is running):

```bash
streamlit run triage/ui.py
```

## Break it on purpose

The `FAKE_LLM` setting in `.env` makes the fake model fail in the same ways real LLM APIs fail in production:

| `FAKE_LLM=`   | Simulates                                                    |
|---------------|--------------------------------------------------------------|
| `off`         | Calls real Gemini (default)                                  |
| `ok`          | Always returns good JSON                                     |
| `malformed`   | Returns JSON wrapped in markdown, with a trailing comma      |
| `invalid`     | Valid JSON, wrong values (`priority: "super urgent"`)        |
| `timeout`     | The API hangs                                                |
| `rate_limit`  | HTTP 429 Too Many Requests                                   |
| `flaky`       | Fails twice, then succeeds                                   |

Restart uvicorn after changing `.env`. Run each mode against `starter/`, then against `solution/`.

## Your exercise (in `triage/starter/main.py`, look for `TODO`)

1. **Contract:** define a Pydantic `TriageResult` with enums for category, priority and sentiment.
2. **Structured output:** ask Gemini for JSON that matches that schema (`response_schema`).
3. **Validate:** never trust model output. Parse it with Pydantic.
4. **Fail well:** add a timeout and retries with backoff for 429/5xx and timeouts.
5. **Fallback:** if everything fails, return a safe result marked `needs_human_review=true`, not a 500 error.

If you get stuck, look at `solution/`.

## Tests

```bash
cd triage/solution && pytest -q
```

Every test runs on the fake model, so no API key is needed.
