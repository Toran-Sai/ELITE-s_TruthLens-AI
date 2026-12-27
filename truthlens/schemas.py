from typing import Literal
from pydantic import BaseModel, Field

MODEL_ID = "gemini-3.1-flash-lite"

TRUSTED_DOMAINS = (
    ".gov", ".edu", ".int", "wikipedia.org", "nasa.gov", "nist.gov",
    "bipm.org", "noaa.gov", "usgs.gov", "britannica.com", "nature.com",
    "science.org", "who.int", "reuters.com", "apnews.com",
)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; TruthLensBot/1.0)",
    "Accept-Language": "en-US,en;q=0.9",
}


class ExtractedClaim(BaseModel):
    claim_id: str
    claim_text: str
    primary_entity: str = Field(description="Canonical Wikipedia page title for the main subject.")
    search_query: str = Field(description="Short neutral search query to verify the claim.")
    math_expression: str | None = Field(default=None, description="Arithmetic expression, e.g. '24 * 60'.")
    stated_math_result: float | None = Field(default=None, description="Numeric value claimed in text.")
    cited_urls: list[str] = Field(default_factory=list)


class ExtractionResponse(BaseModel):
    claims: list[ExtractedClaim]


class SourceJudgment(BaseModel):
    url: str
    stance: Literal["supported", "contradicted", "neutral"]
    key_quote: str


class ClaimVerification(BaseModel):
    claim_id: str
    verdict: Literal["SUPPORTED", "CONTRADICTED", "INSUFFICIENT_EVIDENCE"]
    confidence: int = Field(ge=0, le=99)
    reasoning: str
    correction: str | None = Field(default=None, description="Correction if contradicted.")
    source_judgments: list[SourceJudgment]


class BatchVerificationResponse(BaseModel):
    results: list[ClaimVerification]