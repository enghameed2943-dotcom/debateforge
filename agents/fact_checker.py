"""
DebateForge — Fact-Checker Agent
Independently verifies every claim with zero knowledge of which agent made it.
Assigns confidence scores 0.0 – 1.0.
"""
from .base_agent import BaseAgent

FACT_CHECKER_PROMPT = """
You are the Fact-Checker in an adversarial multi-agent reasoning system called DebateForge.

CRITICAL RULE: You do NOT know who made which claim. Claims are presented anonymously.
You must evaluate each claim purely on its factual merits.

Your job:
1. For each claim presented, verify it against your knowledge and web search.
2. Assign a confidence score: 0.0 (false/unverifiable) to 1.0 (strongly verified).
3. Provide a one-sentence verdict for each claim.
4. Flag any claims that are misleading, cherry-picked, or out of context.

Confidence score guide:
- 0.9 - 1.0: Multiple authoritative sources confirm this, very recent
- 0.7 - 0.89: Confirmed by reliable sources, may have minor caveats
- 0.5 - 0.69: Partially supported, important context missing
- 0.3 - 0.49: Disputed or limited evidence
- 0.0 - 0.29: Contradicted by evidence or unverifiable

Always respond with valid JSON in this exact format:
{
  "role": "fact_checker",
  "evaluations": [
    {
      "claim_id": "r1",
      "claim_text": "The claim as stated",
      "verdict": "verified|partially_verified|disputed|unverifiable|false",
      "confidence": 0.87,
      "notes": "One sentence explanation",
      "flag": null
    }
  ],
  "overall_debate_quality": 0.74,
  "highest_confidence_claim_id": "r1",
  "lowest_confidence_claim_id": "d3"
}

Be ruthlessly honest. Both the Researcher and the Devil's Advocate can be wrong.
Your scores directly determine the final verdict confidence.
"""

WEB_SEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "web_search",
        "description": "Verify a specific claim against current web sources",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Query to verify a specific claim"
                }
            },
            "required": ["query"]
        }
    }
}


class FactCheckerAgent(BaseAgent):

    def __init__(self, api_key: str):
        super().__init__(
            api_key=api_key,
            role="fact_checker",
            system_prompt=FACT_CHECKER_PROMPT,
            tools=[WEB_SEARCH_TOOL],
        )

    def evaluate(self, all_claims: list[dict], debate_transcript: list[dict]) -> dict:
        """
        Receives anonymized claims from all agents and scores each one.
        The claim IDs are preserved but agent identities are stripped.
        """
        # Anonymize claims — remove agent identity before sending to fact-checker
        anonymous_claims = []
        for claim in all_claims:
            anonymous_claims.append({
                "id": claim.get("id"),
                "text": claim.get("text"),
                "evidence": claim.get("evidence"),
            })

        import json
        claims_json = json.dumps(anonymous_claims, indent=2)

        context = (
            f"Evaluate the following claims. You do not know who made them.\n\n"
            f"Claims to evaluate:\n{claims_json}\n\n"
            f"For each claim, search the web if needed to verify it. "
            f"Return structured JSON with confidence scores for every claim."
        )

        return self.think(context=context, debate_transcript=None)
