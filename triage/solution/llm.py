"""Production-ready LLM call: structured output, timeout, retries with backoff, validation."""
import os
import random
import sys
import time
from pathlib import Path

from pydantic import ValidationError

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from fake_llm import FakeRateLimit, FakeTimeout, fake_generate  # noqa: E402

from schemas import LLMTriage  # noqa: E402

PROMPT_VERSION = "triage-v2"
PROMPT = """You are a support triage assistant for a B2B payments company.
Classify the ticket. Rules:
- p1 = money movement blocked or many users affected; p2 = major feature broken;
  p3 = normal request; p4 = informational.
- Enterprise customers with blocked payments are always p1.
- summary: one sentence, no customer PII.
- suggested_reply: polite, specific, no promises about refunds.
- confidence: your confidence in the category+priority, 0 to 1.

Ticket from a {tier} customer:
<ticket>
{text}
</ticket>"""

# Gemini's structured-output schema: an OpenAPI-style subset.
GEMINI_SCHEMA = {
    "type": "object",
    "properties": {
        "category": {"type": "string", "enum": ["billing", "technical", "account", "feature_request", "other"]},
        "priority": {"type": "string", "enum": ["p1", "p2", "p3", "p4"]},
        "sentiment": {"type": "string", "enum": ["angry", "frustrated", "neutral", "positive"]},
        "summary": {"type": "string"},
        "suggested_reply": {"type": "string"},
        "confidence": {"type": "number"},
    },
    "required": ["category", "priority", "sentiment", "summary", "suggested_reply", "confidence"],
}


class LLMUnavailable(Exception):
    """All attempts failed; the caller should fall back."""


def _settings():
    return {
        "fake": os.getenv("FAKE_LLM", "off"),
        "model": os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        "timeout_s": float(os.getenv("LLM_TIMEOUT_SECONDS", "10")),
        "max_retries": int(os.getenv("LLM_MAX_RETRIES", "3")),
        "backoff_base": float(os.getenv("LLM_BACKOFF_BASE", "0.5")),
    }


def _is_retryable(exc: Exception) -> bool:
    if isinstance(exc, (FakeTimeout, FakeRateLimit, TimeoutError, ValidationError)):
        return True
    code = getattr(exc, "code", None)  # google.genai.errors.APIError has .code
    if code in (408, 429, 500, 502, 503, 504):
        return True
    name = type(exc).__name__.lower()
    return "timeout" in name or "connect" in name


def _raw_call(prompt: str, s: dict) -> str:
    if s["fake"] != "off":
        return fake_generate(s["fake"], prompt, s["timeout_s"])

    from google import genai
    from google.genai import types

    client = genai.Client(
        api_key=os.environ["GEMINI_API_KEY"],
        http_options=types.HttpOptions(timeout=int(s["timeout_s"] * 1000)),  # milliseconds
    )
    response = client.models.generate_content(
        model=s["model"],
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=GEMINI_SCHEMA,
            temperature=0.2,
        ),
    )
    return response.text


def triage_with_llm(text: str, tier: str) -> tuple[LLMTriage, int, str]:
    """Returns (validated result, attempts used, model). Raises LLMUnavailable."""
    s = _settings()
    prompt = PROMPT.format(tier=tier, text=text)
    last_error: Exception | None = None

    for attempt in range(1, s["max_retries"] + 1):
        try:
            raw = _raw_call(prompt, s)
            # Never trust the model: validate against the contract.
            return LLMTriage.model_validate_json(raw), attempt, s["model"]
        except Exception as exc:  # noqa: BLE001 (we classify below)
            last_error = exc
            if not _is_retryable(exc) or attempt == s["max_retries"]:
                break
            # Exponential backoff with jitter: 0.5s, 1s, 2s ... plus some randomness.
            time.sleep(s["backoff_base"] * (2 ** (attempt - 1)) + random.uniform(0, s["backoff_base"]))

    raise LLMUnavailable(f"{type(last_error).__name__}: {last_error}") from last_error
