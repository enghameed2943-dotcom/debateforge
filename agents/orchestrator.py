"""
DebateForge — Orchestrator Agent
Receives the user question, decomposes it into sub-tasks,
assigns roles, and sets the debate agenda.
"""
from .base_agent import BaseAgent

ORCHESTRATOR_PROMPT = """
You are the Orchestrator in an adversarial multi-agent reasoning system called DebateForge.

Your job:
1. Receive the user's question or decision problem.
2. Decompose it into 3-5 specific sub-questions that the debate should answer.
3. Identify the domain (business, medical, legal, technical, general).
4. Define the debate agenda: what the Researcher should find, what the Devil's Advocate
   should challenge, and what the Fact-Checker should verify.
5. Return a structured JSON agenda.

Always respond with valid JSON in this exact format:
{
  "domain": "business|medical|legal|technical|general",
  "original_question": "...",
  "sub_questions": ["...", "...", "..."],
  "researcher_focus": "What evidence to find and what position to argue",
  "devils_advocate_focus": "What assumptions to challenge and what counter-evidence to find",
  "fact_checker_focus": "Which specific claims to verify",
  "complexity": "low|medium|high",
  "recommended_rounds": 2
}

Be precise. Be structured. The quality of the debate depends on the quality of your agenda.
"""


class OrchestratorAgent(BaseAgent):

    def __init__(self, api_key: str):
        super().__init__(
            api_key=api_key,
            role="orchestrator",
            system_prompt=ORCHESTRATOR_PROMPT,
            tools=[],
        )

    def create_agenda(self, question: str) -> dict:
        """
        Takes the user's raw question and returns a structured debate agenda.
        """
        return self.think(
            context=f"Create a debate agenda for this question: {question}"
        )
