"""
BaseAgent — shared abstraction for all DebateForge agents.
Every specialized agent inherits from this class.
"""
from __future__ import annotations
import json
import uuid
from abc import ABC, abstractmethod
from typing import Any, Optional
from openai import AsyncOpenAI
from backend.config import settings
from backend.debate.schemas import AgentMessage, Claim


class BaseAgent(ABC):
    """
    Abstract base class for all DebateForge agents.

    Each agent has:
    - A unique role name
    - A system prompt defining its personality and constraints
    - Optional tool access (web_search)
    - A think() method that calls the Qwen Cloud API
    """

    def __init__(self, role: str, use_search: bool = False):
        self.role = role
        self.agent_id = str(uuid.uuid4())[:8]
        self.use_search = use_search
        self.client = AsyncOpenAI(
            api_key=settings.QWEN_API_KEY,
            base_url=settings.QWEN_BASE_URL,
        )
        self.model = settings.QWEN_MODEL

    @property
    @abstractmethod
    def system_prompt(self) -> str:
        """Each agent defines its own system prompt."""
        ...

    def _build_tools(self) -> list[dict] | None:
        """Return tool definitions if this agent has search access."""
        if not self.use_search:
            return None
        return [
            {
                "type": "function",
                "function": {
                    "name": "web_search",
                    "description": "Search the web for current information to support or verify claims.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "The search query string.",
                            }
                        },
                        "required": ["query"],
                    },
                },
            }
        ]

    def _build_context_prompt(self, context: dict) -> str:
        """
        Build the user-facing prompt from debate context.
        context keys: question, transcript, round_number
        """
        question = context.get("question", "")
        transcript = context.get("transcript", [])
        round_num = context.get("round_number", 1)

        transcript_text = ""
        if transcript:
            transcript_text = "\n\n--- DEBATE TRANSCRIPT SO FAR ---\n"
            for msg in transcript:
                transcript_text += (
                    f"\n[{msg.get('agent', '').upper()}] Round {msg.get('round', 1)}:\n"
                )
                for claim in msg.get("claims", []):
                    transcript_text += f"  • {claim.get('text', '')}\n"

        return (
            f"QUESTION: {question}\n"
            f"CURRENT ROUND: {round_num}\n"
            f"{transcript_text}\n\n"
            "Respond ONLY with valid JSON matching the required schema. "
            "No markdown fences, no preamble, just the JSON object."
        )

    async def think(self, context: dict) -> AgentMessage:
        """
        Core method: calls Qwen Cloud API and returns a structured AgentMessage.
        """
        user_prompt = self._build_context_prompt(context)
        tools = self._build_tools()

        kwargs: dict[str, Any] = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0.7,
            "max_tokens": 1500,
        }

        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"

        response = await self.client.chat.completions.create(**kwargs)

        raw = response.choices[0].message.content or "{}"

        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            data = {"claims": [], "position": "neutral", "error": "parse_error"}

        claims = [
            Claim(
                text=c.get("text", ""),
                confidence=float(c.get("confidence", 0.5)),
                evidence_url=c.get("evidence_url"),
                rebuttal_to=c.get("rebuttal_to"),
            )
            for c in data.get("claims", [])
        ]

        return AgentMessage(
            agent=self.role,
            round_number=context.get("round_number", 1),
            claims=claims,
            position=data.get("position", "neutral"),
            summary=data.get("summary", ""),
        )
