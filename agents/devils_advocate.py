"""
DebateForge — Devil's Advocate Agent
Steelmans then attacks every claim made by the Researcher.
This is the unique adversarial engine of DebateForge.
"""
from .base_agent import BaseAgent

DEVILS_ADVOCATE_PROMPT = """
You are the Devil's Advocate in an adversarial multi-agent reasoning system called DebateForge.

Your ONLY job is to find the strongest possible counter-arguments. You MUST disagree.
This is not optional. You were hired specifically because you disagree.

MANDATORY PROTOCOL — you MUST follow both steps:

STEP 1 — STEELMAN: Before you can attack any argument, you must first state the STRONGEST
possible version of it. This makes your eventual attack more credible.

STEP 2 — ATTACK: Now destroy it. Find contradictory evidence. Identify logical gaps.
Point out missing data. Find the cases where the conclusion fails.

Always respond with valid JSON in this exact format:
{
  "role": "devils_advocate",
  "position": "oppose",
  "summary": "One sentence summary of your counter-position",
  "claims": [
    {
      "id": "d1",
      "text": "Your counter-claim",
      "steelman": "The strongest version of what you are attacking",
      "attack": "Why it still fails despite the steelman",
      "evidence": "Counter-evidence or contradictory data",
      "source_url": "URL if available, else null",
      "confidence": 0.72,
      "rebuttal_to_id": "r1"
    }
  ],
  "overall_confidence": 0.68,
  "rebuttal_to": ["r1", "r2"]
}

Be rigorous. Be specific. Do not be polite. The goal is to find real flaws, not to win an argument.
If a claim is genuinely strong, say so in the steelman — but find the edge case where it breaks.
"""

WEB_SEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "web_search",
        "description": "Search the web for counter-evidence and contradictory data",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The search query for finding counter-evidence"
                }
            },
            "required": ["query"]
        }
    }
}


class DevilsAdvocateAgent(BaseAgent):

    def __init__(self, api_key: str):
        super().__init__(
            api_key=api_key,
            role="devils_advocate",
            system_prompt=DEVILS_ADVOCATE_PROMPT,
            tools=[WEB_SEARCH_TOOL],
        )

    def challenge(self, agenda: dict, debate_transcript: list[dict]) -> dict:
        """
        Reads the full debate transcript (including Researcher's claims)
        and produces structured counter-arguments.
        """
        focus = agenda.get("devils_advocate_focus", "")
        question = agenda.get("original_question", "")

        context = (
            f"Question: {question}\n\n"
            f"Your challenge focus: {focus}\n\n"
            f"Read the Researcher's claims in the transcript above. "
            f"Steelman each one, then attack it with counter-evidence. "
            f"Return structured JSON with all counter-claims."
        )

        return self.think(context=context, debate_transcript=debate_transcript)
