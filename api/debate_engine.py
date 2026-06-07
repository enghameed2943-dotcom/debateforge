"""
DebateForge — DebateEngine
The core engine that runs the full adversarial debate loop.
Coordinates all five agents across multiple rounds.
"""
import uuid
import os
from typing import Generator
from agents import (
    OrchestratorAgent,
    ResearcherAgent,
    DevilsAdvocateAgent,
    FactCheckerAgent,
    SynthesizerAgent,
)
from memory.agent_bus import AgentBus
from memory.redis_store import RedisStore


class DebateEngine:
    """
    Runs a complete adversarial debate.

    Flow:
      1. Orchestrator creates agenda
      2. Researcher builds evidence case
      3. Devil's Advocate challenges (reads Researcher output)
      4. Fact-Checker scores all claims independently
      5. Repeat steps 2-4 for N rounds (default 2)
      6. Synthesizer produces final verdict
    """

    MAX_ROUNDS = 3

    def __init__(self, api_key: str = None):
        key = api_key or os.getenv("QWEN_API_KEY", "")
        self.orchestrator = OrchestratorAgent(key)
        self.researcher = ResearcherAgent(key)
        self.devils_advocate = DevilsAdvocateAgent(key)
        self.fact_checker = FactCheckerAgent(key)
        self.synthesizer = SynthesizerAgent(key)
        self.redis = RedisStore()

    # ------------------------------------------------------------------
    # Non-streaming debate (returns complete result)
    # ------------------------------------------------------------------
    def run(self, question: str, domain: str = "general", rounds: int = 2) -> dict:
        debate_id = str(uuid.uuid4())[:12]
        bus = AgentBus(debate_id)

        # Round 0: Orchestrator sets the agenda
        agenda = self.orchestrator.create_agenda(question)
        bus.add_message("orchestrator", str(agenda), metadata={"agenda": agenda})

        rounds = min(rounds, self.MAX_ROUNDS)

        for round_num in range(rounds):
            bus.advance_round()

            # Researcher
            researcher_output = self.researcher.research(
                agenda=agenda,
                debate_transcript=bus.get_transcript(),
            )
            bus.add_message(
                agent_role="researcher",
                content=researcher_output.get("summary", ""),
                claims=researcher_output.get("claims", []),
                position="support",
            )

            # Devil's Advocate
            da_output = self.devils_advocate.challenge(
                agenda=agenda,
                debate_transcript=bus.get_transcript(),
            )
            bus.add_message(
                agent_role="devils_advocate",
                content=da_output.get("summary", ""),
                claims=da_output.get("claims", []),
                position="oppose",
                rebuttal_to=[c.get("id") for c in researcher_output.get("claims", [])],
            )

            # Fact-Checker (anonymous)
            all_claims = bus.get_all_claims()
            fc_output = self.fact_checker.evaluate(
                all_claims=all_claims,
                debate_transcript=bus.get_transcript(),
            )
            bus.add_message(
                agent_role="fact_checker",
                content=f"Evaluated {len(all_claims)} claims",
                metadata={"evaluations": fc_output},
            )

        # Synthesizer
        verdict = self.synthesizer.synthesize(
            agenda=agenda,
            debate_transcript=bus.get_transcript(),
            fact_checker_results=fc_output,
        )
        bus.add_message(
            agent_role="synthesizer",
            content=str(verdict.get("verdict", {}).get("majority_decision", "")),
            metadata={"verdict": verdict},
        )

        result = {
            "debate_id": debate_id,
            "question": question,
            "agenda": agenda,
            "verdict": verdict.get("verdict", {}),
            "transcript": bus.to_dict(),
            "summary": bus.get_summary(),
        }

        # Persist to Redis
        self.redis.save_debate(debate_id, result)

        return result

    # ------------------------------------------------------------------
    # Streaming debate — yields SSE events as agents speak
    # ------------------------------------------------------------------
    def run_stream(
        self, question: str, domain: str = "general", rounds: int = 2
    ) -> Generator[str, None, None]:
        """
        Yields Server-Sent Events as the debate unfolds.
        Each event is a JSON string with {event, agent, content}.
        """
        import json

        debate_id = str(uuid.uuid4())[:12]
        bus = AgentBus(debate_id)

        def sse(event: str, agent: str, content) -> str:
            data = json.dumps({"event": event, "agent": agent, "content": content})
            return f"data: {data}\n\n"

        yield sse("start", "system", {"debate_id": debate_id, "question": question})

        # Orchestrator
        yield sse("thinking", "orchestrator", "Creating debate agenda...")
        agenda = self.orchestrator.create_agenda(question)
        bus.add_message("orchestrator", str(agenda), metadata={"agenda": agenda})
        yield sse("message", "orchestrator", agenda)

        rounds = min(rounds, self.MAX_ROUNDS)
        fc_output = {}

        for round_num in range(rounds):
            bus.advance_round()
            yield sse("round_start", "system", {"round": round_num + 1})

            # Researcher
            yield sse("thinking", "researcher", f"Searching for evidence (round {round_num + 1})...")
            researcher_output = self.researcher.research(
                agenda=agenda,
                debate_transcript=bus.get_transcript(),
            )
            bus.add_message(
                agent_role="researcher",
                content=researcher_output.get("summary", ""),
                claims=researcher_output.get("claims", []),
                position="support",
            )
            yield sse("message", "researcher", researcher_output)

            # Devil's Advocate
            yield sse("thinking", "devils_advocate", f"Building counter-arguments (round {round_num + 1})...")
            da_output = self.devils_advocate.challenge(
                agenda=agenda,
                debate_transcript=bus.get_transcript(),
            )
            bus.add_message(
                agent_role="devils_advocate",
                content=da_output.get("summary", ""),
                claims=da_output.get("claims", []),
                position="oppose",
            )
            yield sse("message", "devils_advocate", da_output)

            # Fact-Checker
            yield sse("thinking", "fact_checker", "Verifying all claims independently...")
            all_claims = bus.get_all_claims()
            fc_output = self.fact_checker.evaluate(
                all_claims=all_claims,
                debate_transcript=bus.get_transcript(),
            )
            bus.add_message(
                agent_role="fact_checker",
                content=f"Evaluated {len(all_claims)} claims",
                metadata={"evaluations": fc_output},
            )
            yield sse("message", "fact_checker", fc_output)

        # Synthesizer
        yield sse("thinking", "synthesizer", "Reading full debate, preparing verdict...")
        verdict = self.synthesizer.synthesize(
            agenda=agenda,
            debate_transcript=bus.get_transcript(),
            fact_checker_results=fc_output,
        )
        bus.add_message(
            agent_role="synthesizer",
            content=str(verdict.get("verdict", {}).get("majority_decision", "")),
            metadata={"verdict": verdict},
        )
        yield sse("verdict", "synthesizer", verdict)

        result = {
            "debate_id": debate_id,
            "question": question,
            "agenda": agenda,
            "verdict": verdict.get("verdict", {}),
            "transcript": bus.to_dict(),
            "summary": bus.get_summary(),
        }
        self.redis.save_debate(debate_id, result)
        yield sse("complete", "system", bus.get_summary())
