"""
AgentBus — the shared message queue for all agents in a debate.
Every agent reads from and writes to this bus.
"""
from __future__ import annotations
from backend.debate.schemas import AgentMessage


class AgentBus:
    """
    Manages the debate transcript.
    Provides context slices to each agent so they can
    read what all previous agents have said.
    """

    def __init__(self, debate_id: str):
        self.debate_id = debate_id
        self.messages: list[AgentMessage] = []

    def add(self, message: AgentMessage) -> None:
        self.messages.append(message)

    def as_context(self) -> list[dict]:
        """
        Serialize all messages into a compact format
        suitable for insertion into agent prompts.
        """
        return [
            {
                "agent": msg.agent,
                "round": msg.round_number,
                "position": msg.position,
                "summary": msg.summary,
                "claims": [
                    {
                        "id": c.id,
                        "text": c.text,
                        "confidence": c.confidence,
                        "verdict": c.verdict,
                        "rebuttal_to": c.rebuttal_to,
                    }
                    for c in msg.claims
                ],
            }
            for msg in self.messages
        ]

    def get_by_agent(self, agent_name: str) -> list[AgentMessage]:
        return [m for m in self.messages if m.agent == agent_name]

    def last_round_messages(self, round_number: int) -> list[AgentMessage]:
        return [m for m in self.messages if m.round_number == round_number]

    def __len__(self) -> int:
        return len(self.messages)
