"""The API contract. Downstream systems depend on exactly this shape."""
from enum import Enum

from pydantic import BaseModel, Field


class Category(str, Enum):
    billing = "billing"
    technical = "technical"
    account = "account"
    feature_request = "feature_request"
    other = "other"


class Priority(str, Enum):
    p1 = "p1"  # business stopped / money at risk
    p2 = "p2"  # major degradation
    p3 = "p3"  # normal
    p4 = "p4"  # low / informational


class Sentiment(str, Enum):
    angry = "angry"
    frustrated = "frustrated"
    neutral = "neutral"
    positive = "positive"


class TicketIn(BaseModel):
    ticket_id: str = Field(min_length=1, max_length=64)
    text: str = Field(min_length=5, max_length=5000)
    customer_tier: str = Field(default="standard", pattern="^(standard|premium|enterprise)$")


class LLMTriage(BaseModel):
    """What we ask the model for: only the fields it should decide."""
    category: Category
    priority: Priority
    sentiment: Sentiment
    summary: str = Field(max_length=200)
    suggested_reply: str = Field(max_length=1000)
    confidence: float = Field(ge=0, le=1)


class TriageResult(LLMTriage):
    """What we return: model fields plus metadata the application owns."""
    ticket_id: str
    needs_human_review: bool = False
    source: str = "llm"          # llm | fallback
    attempts: int = 1
    latency_ms: int = 0
    model: str = ""
    prompt_version: str = ""
