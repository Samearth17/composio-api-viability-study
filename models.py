"""Shared Pydantic models for the API viability research pipeline."""

from enum import Enum
from typing import List

from pydantic import BaseModel, Field, validator


class AccessModel(str, Enum):
    SELF_SERVE_FREE = "Self-serve Free"
    SELF_SERVE_PAID = "Self-serve Paid"
    GATED_PARTNER = "Gated/Partner"
    UNKNOWN = "Unknown"


class Breadth(str, Enum):
    BROAD = "Broad"
    NARROW = "Narrow"
    UNKNOWN = "Unknown"


class AppResearch(BaseModel):
    app_name: str
    category: str
    description: str = Field(..., max_length=1000)
    auth_methods: List[str] = Field(default_factory=list)
    self_serve_vs_gated: AccessModel = AccessModel.UNKNOWN
    api_surface: str = "Unknown"
    api_breadth: Breadth = Breadth.UNKNOWN
    has_mcp: bool = False
    buildability_verdict: str = "Unknown"
    evidence_urls: List[str] = Field(default_factory=list)
    confidence_score: float = Field(default=0.0, ge=0.0, le=1.0)
    verification_status: str = "Unverified"

    @validator("description")
    def trim_description(cls, value: str) -> str:
        return " ".join(value.split())[:150]

    @validator("verification_status")
    def valid_verification_status(cls, value: str) -> str:
        allowed = {"Unverified", "Agent-Verified", "Human-Verified", "Needs Human Review"}
        return value if value in allowed else "Unverified"

