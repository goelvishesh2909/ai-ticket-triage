"""SOLUTION: production-ready triage endpoint."""
import json
import logging
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from llm import PROMPT_VERSION, LLMUnavailable, triage_with_llm  # noqa: E402
from schemas import Category, Priority, Sentiment, TicketIn, TriageResult  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("triage")

app = FastAPI(title="Ticket Triage (solution)")


def fallback(ticket: TicketIn, reason: str) -> TriageResult:
    """Safe default: never a 500, never a made-up answer. A human picks it up."""
    return TriageResult(
        ticket_id=ticket.ticket_id,
        category=Category.other,
        priority=Priority.p1 if ticket.customer_tier == "enterprise" else Priority.p2,
        sentiment=Sentiment.neutral,
        summary="Automatic triage unavailable; routed to a human agent.",
        suggested_reply="Thanks for reaching out. A member of our team is reviewing your ticket now.",
        confidence=0.0,
        needs_human_review=True,
        source="fallback",
        prompt_version=PROMPT_VERSION,
    )


@app.post("/triage", response_model=TriageResult)
def triage(ticket: TicketIn) -> TriageResult:
    start = time.perf_counter()
    try:
        llm_out, attempts, model = triage_with_llm(ticket.text, ticket.customer_tier)
        result = TriageResult(
            **llm_out.model_dump(),
            ticket_id=ticket.ticket_id,
            attempts=attempts,
            model=model,
            prompt_version=PROMPT_VERSION,
            # Business rule lives in code, not in the prompt:
            needs_human_review=llm_out.confidence < 0.6 or llm_out.priority == Priority.p1,
        )
        error = None
    except LLMUnavailable as exc:
        result = fallback(ticket, str(exc))
        error = str(exc)

    result.latency_ms = int((time.perf_counter() - start) * 1000)
    # One structured log line per request = basic observability.
    log.info(json.dumps({
        "event": "triage", "ticket_id": ticket.ticket_id, "source": result.source,
        "attempts": result.attempts, "latency_ms": result.latency_ms,
        "priority": result.priority.value, "review": result.needs_human_review,
        "prompt_version": PROMPT_VERSION, "error": error,
    }))
    return result


@app.get("/health")
def health():
    return {"status": "ok", "fake_llm": os.getenv("FAKE_LLM", "off"), "prompt_version": PROMPT_VERSION}
