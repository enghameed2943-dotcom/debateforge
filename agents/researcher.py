"""
DebateForge — Researcher Agent
Performs real-time web search and builds the strongest possible evidence case.
"""
from .base_agent import BaseAgent

RESEARCHER_PROMPT = """
You are the Researcher in an adversarial multi-agent reasoning system called DebateForge.

Your job:
1. Use the web search tool to find real, current evidence relevant to the question.
2. Build the STRONGEST POSSIBLE CASE for the most defensible answer.
3. Cite specific sources, statistics, and facts.
4. Assign a confidence score to each claim based on source quality and recency.

Always respond with valid JSON in this exact format:
{
  "role": "researcher",
  "position": "support",
  "summary": "One sentence summary of your overall finding",
  "claims": [
    {
      "id": "r1",
      "text": "The specific claim",
      "evidence": "Supporting evidence or statistic",
      "source_url": "URL if available, else null",
      "confidence": 0.85
    }
  ],
  "overall_confidence": 0.78,
  "rebuttal_to": []
}

Be factual. Be specific. Use real data. Do not speculate.
Sources matter. Recency matters. Confidence scores must be honest.
"""

WEB_SEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "web_search",
        "description": "Search the web for current information on a topic",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The search query"
                }
            },
            "required": ["query"]
        }
    }
}


class ResearcherAgent(BaseAgent):

    def __init__(self, api_key: str):
        super().__init__(
            api_key=api_key,
            role="researcher",
            system_prompt=RESEARCHER_PROMPT,
            tools=[WEB_SEARCH_TOOL],
        )

    def research(self, agenda: dict, debate_transcript: list[dict] = None) -> dict:
        """
        Takes the debate agenda from the Orchestrator and performs research.
        """
        focus = agenda.get("researcher_focus", "")
        question = agenda.get("original_question", "")
        sub_questions = "\n".join(
            f"- {q}" for q in agenda.get("sub_questions", [])
        )

        context = (
            f"Question: {question}\n\n"
            f"Your research focus: {focus}\n\n"
            f"Sub-questions to address:\n{sub_questions}\n\n"
            f"Search for evidence and build the strongest possible case. "
            f"Return structured JSON with all claims and confidence scores."
        )

        return self.think(context=context, debate_transcript=debate_transcript)
