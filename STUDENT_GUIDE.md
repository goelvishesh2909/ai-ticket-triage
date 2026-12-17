# Student guide · Module 3: put an LLM behind your endpoint

**What you'll build:** the Module 3 hands-on from the course outline. A FastAPI endpoint that takes a business input
(a vendor invoice PDF), calls an LLM (Gemini), **validates structured output** and returns the result to the app.

**What's ready-made (not this module):** the Streamlit app *Ledgerline* (Module 4), the sample invoices, and the
vendor / PO records. **What you write:** the part in between: schema, Pydantic, retries, fallback.

**Tools:**
- **Google Antigravity** to write code. It's an editor with an AI agent built in: you describe a change, it edits the files, you review.
- **The terminal** (Antigravity's built-in one is fine) to *run* things: install, start servers, run tests.
- **Google AI Studio** in your browser for the in-class exercise. No setup needed.

> The rule for the whole course: **you may let the agent write the code, but you must be able to explain every line it wrote.**

---

## Before class (15 minutes)

### Step 0 · Get the code (terminal)

```bash
git clone https://github.com/goelvishesh2909/ai-ticket-triage.git
cd ai-ticket-triage
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # Windows: copy .env.example .env
```

Then open the `ai-ticket-triage` folder in Antigravity (File → Open Folder). Open its terminal panel and run the
`activate` line there too. You'll see `(.venv)` at the start of the prompt.

### Step 1 · Get your Gemini API key

1. Go to **https://aistudio.google.com/apikey**, sign in, click **Create API key**.
2. Open `.env` in Antigravity and paste the key after `GEMINI_API_KEY=` (no quotes). Save.

```
GEMINI_API_KEY=your-key-here
GEMINI_MODEL=gemini-3.5-flash-lite
FAKE_LLM=off
```

**Key rules (part of the lesson):**
- A key is a password with a bill attached. Never paste it into chat, screenshots, code, **or the AI agent's chat**.
- It lives only in `.env`, which Git ignores. `git status` should not list `.env`.
- Don't add billing. The free tier is enough for this lab.

**No key or no internet?** Set `FAKE_LLM=ok`. A built-in fake model returns the right answer for each sample invoice.

### Step 2 · Check your setup (terminal)

```bash
python check_setup.py --live
```

✅ It ends with *"All good. You're ready."*

---

## In class (8 minutes): loose prompt vs structured output

No code. In **AI Studio** (aistudio.google.com):

1. Upload `invoices/samples/pdf/02_brightline_total_error.pdf`.
2. Type: `What does this invoice say? Summarise it for me.` Compare your answer with your neighbour's.
3. Turn on **Structured output**, paste the schema from `invoices/samples/schema.json`, set **Thinking level** to **Minimal**. Prompt:
   `Extract this vendor invoice. Copy what the document says; don't calculate or fix anything.` Run again.
4. Answer: Is `total` a number now? Same fields as your neighbour? **Does the total equal the sum of the lines?**

Then watch the instructor run the same invoice through the prototype and production backends in Ledgerline.

---

## Homework: finish the starter endpoint (about 2 hours)

You'll edit one file: **`invoices/starter/main.py`**. The finished version is in `invoices/solution/`. Try not to
peek until you're done; then compare.

### Run it first, see it break (terminal)

Use three terminal tabs, each with the venv active, all starting from the repo root:

```bash
cd invoices/starter && uvicorn main:app --reload --port 8000     # tab 1: your backend
```
```bash
cd invoices/solution && uvicorn main:app --port 8001             # tab 2: the finished backend
```
```bash
streamlit run invoices/ui.py                                     # tab 3: the app
```

In the app, open **Prototype vs production** and click **Run on both** for a few invoices. Write down what your
backend (left) gets wrong. Also open **http://127.0.0.1:8000/docs** and try `POST /invoices/extract` there.

### Then fix it, one TODO at a time, with Antigravity

For each step: **(1)** give the agent the prompt, **(2)** read the diff before accepting, **(3)** run the check in
the terminal, **(4)** write one sentence in your notes on what changed and why.

| # | Concept | Prompt to give the agent (edit as you like) | Check (terminal / app) |
|---|---|---|---|
| 1 | Pydantic contract | *"In invoices/starter/main.py, do TODO 1: add Pydantic models LineItem and InvoiceExtraction. Dates as date, amounts as non-negative floats, currency as an Enum with only USD, vendor_ein matching NN-NNNNNNN, at least one line item. Don't change anything else."* | `uvicorn` reloads with no errors; the models show up in `/docs` |
| 2 | Structured output | *"Do TODO 2: pass a GenerateContentConfig with response_mime_type application/json, a response_schema for the invoice, and temperature 0."* | Run on both: your answer is now clean JSON every time |
| 3 | Validate | *"Do TODO 3: replace json.loads with InvoiceExtraction.model_validate_json. If validation fails, retry the model call once."* | Set `FAKE_LLM=invalid`, restart: no crash |
| 4 | Business checks | *"Do TODO 4: add checks that the line items add up to the subtotal, subtotal plus tax equals total, and due date is after invoice date. Any failure sets status needs_review with a reason."* | Invoice 02 → `needs_review`, reason mentions the total |
| 5 | Fail well | *"Do TODO 5: add a 15 second timeout, retry on 429, 5xx and timeouts with exponential backoff and jitter, max 3 attempts. If all fail, return status fallback, never a 500."* | `FAKE_LLM=timeout` and `FAKE_LLM=rate_limit` → `fallback`, no 500 |

**Done when:** your backend gives the same decision as production on all 8 invoices in the comparison tab, and

```bash
python -m pytest invoices/solution -q       # the reference tests: all green
```

**Stretch:** point `run_samples.py` at your backend, add the PO-match and duplicate checks (copy the idea from
`invoices/solution/checks.py`), log the prompt version and model with every request.

### Working with the agent well
- **One TODO per prompt.** Small changes are easy to review; big ones hide mistakes.
- **Say what not to touch.** "Don't change anything else" saves a lot of cleanup.
- **Read the diff.** If you can't explain a line, ask the agent *"explain this line"* before accepting.
- **Run it yourself.** The agent saying "done" isn't a test. The terminal is.
- **Stuck on an error?** Paste the error text (never your key) into the agent and ask what it means first, then for a fix.

---

## How the pieces fit

```
Ledgerline (Streamlit)  --POST JSON-->  FastAPI backend  --PDF + prompt-->  Gemini
        ^                                  |  validate (Pydantic)
        |                                  |  check against records
        +------------ JSON decision -------+  retry / fallback, log
```

The front end holds no key and no rules. The backend owns both. The model only reads.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `command not found: uvicorn` or `streamlit` | The venv isn't active in that terminal: run the `activate` line |
| `Address already in use` | That port is taken: stop the old server (Ctrl+C) or use another port |
| `404 ... model not found` | Check `GEMINI_MODEL` in `.env` is `gemini-3.5-flash-lite` |
| `429 RESOURCE_EXHAUSTED` | Free-tier limit: wait a minute, or use `FAKE_LLM=ok` |
| `503 UNAVAILABLE` / high demand | Gemini is busy. Your retries and fallback should handle it; that's the point |
| App says "Backend offline" | Start the backend on port 8001 (tab 2) |
| Changed `.env` but nothing happened | Restart the backend: `.env` is read at start-up |
