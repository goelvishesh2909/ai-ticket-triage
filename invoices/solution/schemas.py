"""The API contract. The payments system depends on exactly this shape."""
from datetime import date
from enum import Enum

from pydantic import BaseModel, Field, model_validator


class Currency(str, Enum):
    USD = "USD"


class Status(str, Enum):
    auto_approve = "auto_approve"    # straight to the payment run
    needs_review = "needs_review"    # an AP clerk or approver looks at it
    fallback = "fallback"            # the model failed; manual entry


class InvoiceIn(BaseModel):
    """One invoice: either its text (e.g. from OCR) or the PDF itself, base64-encoded."""
    document_id: str = Field(min_length=1, max_length=128)
    text: str | None = Field(default=None, min_length=20, max_length=20000)
    pdf_base64: str | None = Field(default=None, max_length=14_000_000)  # about a 10 MB PDF

    @model_validator(mode="after")
    def one_of_text_or_pdf(self):
        if not self.text and not self.pdf_base64:
            raise ValueError("send either text or pdf_base64")
        return self


class LineItem(BaseModel):
    description: str = Field(max_length=300)
    quantity: float = Field(gt=0)
    unit_price: float = Field(ge=0)
    amount: float = Field(ge=0)


class InvoiceExtraction(BaseModel):
    """What we ask the model for: only what is printed on the invoice."""
    vendor_name: str = Field(min_length=1, max_length=200)
    vendor_ein: str | None = Field(default=None, pattern=r"^\d{2}-\d{7}$")  # US Employer ID Number
    invoice_number: str = Field(min_length=1, max_length=64)
    invoice_date: date
    due_date: date
    po_number: str | None = None
    payment_terms: str | None = None
    currency: Currency
    line_items: list[LineItem] = Field(min_length=1)
    subtotal: float = Field(ge=0)
    tax: float = Field(ge=0)
    total: float = Field(ge=0)
    confidence: float = Field(ge=0, le=1)


class Check(BaseModel):
    name: str
    passed: bool
    detail: str = ""


class InvoiceResult(BaseModel):
    """What we return: the extraction plus the decisions the application owns."""
    document_id: str
    status: Status
    reasons: list[str] = []
    checks: list[Check] = []
    invoice: InvoiceExtraction | None = None
    attempts: int = 0
    latency_ms: int = 0
    model: str = ""
    prompt_version: str = ""
