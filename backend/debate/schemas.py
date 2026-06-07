"""
Debate schemas — typed data structures for all inter-agent communication.
Using strict JSON schemas forces agents to be precise.
"""
from __future__ import annotations
from typing import Optional, Literal
from pydantic import BaseModel, Field
import uuid
from datetime import datetime


class Claim(BaseModel):
    """A single factual claim made by an agent."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    text: str
    confidence: float = Field(ge=0.0, le=1.0, default=0.5)
    evidence_url: Optional[str] = None
    verdict: Optional[Literal["verified", "contested", "false", "unverifiable"]] = None
    rebuttal_to: Optional[str] = None


class AgentMessage(BaseModel):
    """A full message from one agent in the debate."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    agent: str
    round_number: int = 1
    claims: list[Claim] = []
    position: Literal["support", "oppose", "neutral"] = "neutral"
    summary: str = ""
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class MinorityDissent(BaseModel):
    position: str
    strongest_argument: str
    confidence: float = Field(ge=0.0, le=1.0)


class MajorityArgument(BaseModel):
    argument: str
    confidence: float = Field(ge=0.0, le=1.0)


class DebateVerdict(BaseModel):
    """Final structured verdict produced by the Synthesizer."""
    decision: str
    overall_confidence: float = Field(ge=0.0, le=1.0)
    majority_arguments: list[MajorityArgument] = []
    minority_dissent: Optional[MinorityDissent] = None
    recommendation: str = ""
    caveat: str = ""


class DebateRequest(BaseModel):
    question: str = Field(min_length=10, max_length=1000)
    domain: Literal["business", "medical", "legal", "technical", "general"] = "general"
    max_rounds: int = Field(ge=1, le=3, default=3)


class DebateResult(BaseModel):
    """Complete debate result returned to client."""
    debate_id: str
    question: str
    domain: str
    rounds_completed: int
    transcript: list[AgentMessage]
    verdict: Optional[DebateVerdict] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    duration_seconds: Optional[float] = None
