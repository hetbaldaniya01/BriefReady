"""Data shapes shared by the rules, the AI layer and the API."""

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


class Classification(str, Enum):
    CONFIRMED = "confirmed"
    UNCLEAR = "unclear"
    MISSING = "missing"
    CONFLICT = "conflict"


class Category(str, Enum):
    DELIVERABLE = "deliverable"
    FEATURE = "feature"
    FUNCTIONAL = "functional"
    TECHNICAL = "technical"
    CONSTRAINT = "constraint"
    DEADLINE = "deadline"
    RESPONSIBILITY = "responsibility"
    BUDGET = "budget"
    ACCEPTANCE = "acceptance"
    DEPENDENCY = "dependency"


class Priority(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class Evidence(BaseModel):
    """A passage taken from the original request. The quote is always sliced
    from the source text, never copied from model output."""

    quote: str
    start: int
    end: int


class Requirement(BaseModel):
    title: str
    description: str = ""
    category: Category
    classification: Classification
    evidence: list[Evidence] = Field(default_factory=list)
    explanation: str = ""
    confidence: float = Field(ge=0.0, le=1.0)
    origin: Literal["ai", "rules"]


class ClarificationQuestion(BaseModel):
    text: str
    priority: Priority
    category: Category
    about: str


class AnalysisResult(BaseModel):
    mode: Literal["ai", "rules_only"]
    requirements: list[Requirement]
    questions: list[ClarificationQuestion]
    counts: dict[str, int]
    warnings: list[str] = Field(default_factory=list)


# Shapes the LLM must return. Nothing from the model is trusted until it validates.

class AIRequirement(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=1000)
    category: Category
    classification: Classification
    evidence_quotes: list[str] = Field(default_factory=list, max_length=5)
    explanation: str = Field(default="", max_length=1000)
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)


class AIPayload(BaseModel):
    requirements: list[AIRequirement] = Field(max_length=100)
