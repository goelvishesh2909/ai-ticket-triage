"""STARTER: the 'prototype' version. It works on the happy path.

Try it with FAKE_LLM=malformed / invalid / timeout / rate_limit and watch what happens.
Then fix the TODOs one by one.
"""
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
load_dotenv(ROOT.parent / ".env")

from fake_llm import fake_generate  # noqa: E402

FAKE_LLM = os.getenv("FAKE_LLM", "off")
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

app = FastAPI(title="Ticket Triage (starter)")


class TicketIn(BaseModel):
    ticket_id: str
    text: str
    customer_tier: str = "standard"


# TODO 1 (contract): define TriageResult with category / priority / sentiment as Enums,
#         summary, suggested_reply, confidence (0..1) and needs_human_review (bool).


PROMPT = """You are a support triage assistant. Read the ticket and reply in JSON with keys:
category, priority, sentiment, summary, suggested_reply, confidence.

Ticket ({tier} customer): {text}"""


def call_llm(prompt: str) -> str:
    if FAKE_LLM != "off":
        return fake_generate(FAKE_LLM, prompt)

    from google import genai
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    # TODO 2 (structured output): pass a config with response_mime_type="application/json"
    #         and response_schema=TriageResult.
    # TODO 4 (fail well): add a timeout, and retry on 429 / 5xx / timeouts with backoff.
    response = client.models.generate_content(model=MODEL, contents=prompt)
    return response.text


@app.post("/triage")
def triage(ticket: TicketIn):
    raw = call_llm(PROMPT.format(tier=ticket.customer_tier, text=ticket.text))
    # TODO 3 (validate): parse with TriageResult.model_validate_json(raw), not json.loads.
    # TODO 5 (fallback): if everything fails, return a safe result with needs_human_review=True.
    return json.loads(raw)


@app.get("/health")
def health():
    return {"status": "ok", "fake_llm": FAKE_LLM}
