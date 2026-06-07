"""
DebateEngine — runs the full adversarial debate loop.
Manages agent sequencing, transcript building, and round control.
"""
from __future__ import annotations
import asyncio
import uuid
import time
from typing import AsyncGenerator
from backend.agents.agents import (
    OrchestratorAgent,
    ResearcherAgent,
    DevilsAdvocateAgent,
    FactCheckerAgent,
    SynthesizerAgent,
)
from backend.debate.schemas import (
    AgentMessage,
    DebateRequest,
    DebateResult,
    DebateVerdict,
)
from backend.debate.bus import AgentBus
from backend.memory.redis_store import DebateMemory
import json
import logging

logger = logging.getLogger(__name__)


class DebateEngine:
    """
    Orchestrates a full multi-agent debate.

    Flow per round:
      Orchestrator → Researcher → Devil's Advocate → Fact-Checker
    Final:
      Synthesizer → Verdict

    The AgentBus holds the full transcript so every agent
    can read what all previous agents said.
    """

    def __init__(self):
        self.orchestrator = OrchestratorAgent()
        self.researcher = ResearcherAgent()
        self.devils_advocate = DevilsAdvocateAgent()
        self.fact_checker = FactCheckerAgent()
        self.synthesizer = SynthesizerAgent()
        self.memory = DebateMemory()

    async def run(
        self,
        request: DebateRequest,
        debate_id: str | None = None,
    ) -> DebateResult:
        """Run a full debate and return the complete result."""
        debate_id = debate_id or str(uuid.uuid4())
        bus = AgentBus(debate_id=debate_id)
        start_time = time.monotonic()

        context = {
            "question": request.question,
            "domain": request.domain,
            "transcript": [],
            "round_number": 0,
        }

        # Step 1: Orchestrator sets the agenda
        logger.info(f"[{debate_id}] Orchestrator thinking...")
        orch_msg = await self.orchestrator.think(context)
        bus.add(orch_msg)
        context["transcript"] = bus.as_context()

        # Steps 2-4: Debate rounds
        for round_num in range(1, request.max_rounds + 1):
            context["round_number"] = round_num
            logger.info(f"[{debate_id}] Round {round_num} starting...")

            researcher_msg = await self.researcher.think(context)
            bus.add(researcher_msg)
            context["transcript"] = bus.as_context()

            advocate_msg = await self.devils_advocate.think(context)
            bus.add(advocate_msg)
            context["transcript"] = bus.as_context()

            checker_msg = await self.fact_checker.think(context)
            bus.add(checker_msg)
            context["transcript"] = bus.as_context()

        # Step 5: Synthesizer produces final verdict
        logger.info(f"[{debate_id}] Synthesizer producing verdict...")
        synth_msg = await self.synthesizer.think(context)
        bus.add(synth_msg)

        verdict = self._extract_verdict(synth_msg)
        duration = time.monotonic() - start_time

        result = DebateResult(
            debate_id=debate_id,
            question=request.question,
            domain=request.domain,
            rounds_completed=request.max_rounds,
            transcript=bus.messages,
            verdict=verdict,
            duration_seconds=round(duration, 2),
        )

        await self.memory.save_debate(result)
        return result

    async def stream(
        self,
        request: DebateRequest,
        debate_id: str | None = None,
    ) -> AsyncGenerator[str, None]:
        """
        Stream debate events as Server-Sent Events (SSE).
        Each event is a JSON string the frontend consumes live.
        """
        debate_id = debate_id or str(uuid.uuid4())
        bus = AgentBus(debate_id=debate_id)

        context = {
            "question": request.question,
            "domain": request.domain,
            "transcript": [],
            "round_number": 0,
        }

        yield self._sse("debate_started", {"debate_id": debate_id, "question": request.question})

        # Orchestrator
        orch_msg = await self.orchestrator.think(context)
        bus.add(orch_msg)
        context["transcript"] = bus.as_context()
        yield self._sse("agent_message", orch_msg.model_dump(mode="json"))

        # Rounds
        for round_num in range(1, request.max_rounds + 1):
            context["round_number"] = round_num
            yield self._sse("round_started", {"round": round_num})

            for agent, agent_obj in [
                ("researcher", self.researcher),
                ("devils_advocate", self.devils_advocate),
                ("fact_checker", self.fact_checker),
            ]:
                yield self._sse("agent_thinking", {"agent": agent, "round": round_num})
                msg = await agent_obj.think(context)
                bus.add(msg)
                context["transcript"] = bus.as_context()
                yield self._sse("agent_message", msg.model_dump(mode="json"))

            yield self._sse("round_complete", {"round": round_num})

        # Synthesizer
        yield self._sse("agent_thinking", {"agent": "synthesizer", "round": "final"})
        synth_msg = await self.synthesizer.think(context)
        bus.add(synth_msg)
        yield self._sse("agent_message", synth_msg.model_dump(mode="json"))

        verdict = self._extract_verdict(synth_msg)
        yield self._sse("verdict", verdict.model_dump(mode="json") if verdict else {})
        yield self._sse("debate_complete", {"debate_id": debate_id})

    def _sse(self, event: str, data: dict) -> str:
        return f"event: {event}\ndata: {json.dumps(data)}\n\n"

    def _extract_verdict(self, synth_msg: AgentMessage) -> DebateVerdict | None:
        """Parse verdict from the synthesizer's raw claims."""
        try:
            verdict_claim = next(
                (c for c in synth_msg.claims if "VERDICT:" in c.text), None
            )
            if not verdict_claim:
                return None

            dissent_claim = next(
                (c for c in synth_msg.claims if "MINORITY DISSENT:" in c.text), None
            )

            return DebateVerdict(
                decision=verdict_claim.text.replace("VERDICT:", "").strip(),
                overall_confidence=verdict_claim.confidence,
                minority_dissent=(
                    {
                        "position": "dissent",
                        "strongest_argument": dissent_claim.text.replace(
                            "MINORITY DISSENT:", ""
                        ).strip(),
                        "confidence": dissent_claim.confidence,
                    }
                    if dissent_claim
                    else None
                ),
            )
        except Exception as e:
            logger.error(f"Verdict extraction failed: {e}")
            return None
