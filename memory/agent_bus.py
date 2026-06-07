"""
DebateForge — AgentBus
Central message bus that manages the debate transcript and
exposes it to each agent as structured context.
All agent communication passes through here.
"""
import uuid
import time
from dataclasses import dataclass, field, asdict
from typing import Optional


@dataclass
class DebateMessage:
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    round_number: int = 0
    agent_role: str = ""
    content: str = ""
    claims: list = field(default_factory=list)
    position: str = "neutral"
    rebuttal_to: list = field(default_factory=list)
    timestamp: float = field(default_factory=time.time)
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


class AgentBus:
    """
    Manages the full debate transcript.
    Agents call add_message() to publish their output.
    The transcript is available to all agents via get_transcript().
    """

    def __init__(self, debate_id: str):
        self.debate_id = debate_id
        self.transcript: list[DebateMessage] = []
        self.current_round = 0
        self.created_at = time.time()

    def add_message(
        self,
        agent_role: str,
        content: str,
        claims: list = None,
        position: str = "neutral",
        rebuttal_to: list = None,
        metadata: dict = None,
    ) -> DebateMessage:
        msg = DebateMessage(
            round_number=self.current_round,
            agent_role=agent_role,
            content=content,
            claims=claims or [],
            position=position,
            rebuttal_to=rebuttal_to or [],
            metadata=metadata or {},
        )
        self.transcript.append(msg)
        return msg

    def advance_round(self):
        self.current_round += 1

    def get_transcript(self) -> list[dict]:
        """Returns transcript as list of dicts for agent context."""
        return [
            {"role": msg.agent_role, "content": msg.content}
            for msg in self.transcript
        ]

    def get_all_claims(self) -> list[dict]:
        """
        Collects all claims from all agents for the Fact-Checker.
        Claims are returned with agent identity for internal tracking
        but the Fact-Checker receives anonymized versions.
        """
        all_claims = []
        for msg in self.transcript:
            for claim in msg.claims:
                all_claims.append({
                    **claim,
                    "_agent_role": msg.agent_role,
                })
        return all_claims

    def get_summary(self) -> dict:
        return {
            "debate_id": self.debate_id,
            "total_messages": len(self.transcript),
            "rounds_completed": self.current_round,
            "agents_participated": list({m.agent_role for m in self.transcript}),
            "total_claims": sum(len(m.claims) for m in self.transcript),
            "duration_seconds": round(time.time() - self.created_at, 1),
        }

    def to_dict(self) -> dict:
        return {
            "debate_id": self.debate_id,
            "transcript": [m.to_dict() for m in self.transcript],
            "summary": self.get_summary(),
        }
