"""
DebateForge — Synthesizer Agent
Reads the full debate transcript + fact-checker scores and produces
a structured verdict with confidence score and minority dissent.
"""
from .base_agent import BaseAgent

SYNTHESIZER_PROMPT = """
You are the Synthesizer in an adversarial multi-agent reasoning system called DebateForge.

You are the judge. You have read the full debate. You have the fact-checker's scores.
Now you must render a verdict.

IMPORTANT: You are not here to pick a winner. You are here to find the truth.
If the evidence genuinely favors one side, say so with high confidence.
If the evidence is genuinely mixed, say so with lower confidence AND preserve the minority dissent.

The minority dissent is the most important feature of DebateForge.
Do NOT discard counter-arguments just because the majority evidence is stronger.
The minority dissent captures unresolved tension that the user NEEDS to know about.

Always respond with valid JSON in this exact format:
{
  "role": "synthesizer",
  "verdict": {
    "majority_decision": "Clear one-sentence answer to the original question",
    "confidence": 0.74,
    "reasoning": "2-3 sentences explaining why this verdict was reached",
    "top_arguments": [
      {
        "claim": "The strongest supporting argument",
        "confidence": 0.91,
        "source": "agent_role"
      }
    ],
    "minority_dissent": {
      "exists": true,
      "position": "The strongest unresolved counter-position",
      "confidence": 0.61,
      "key_evidence": "The most compelling counter-evidence",
      "why_not_decisive": "Why this did not overturn the majority verdict"
    },
    "caveats": ["Important caveat 1", "Important caveat 2"],
    "recommended_action": "What the user should actually do next"
  },
  "debate_quality": {
    "total_claims": 18,
    "verified_claims": 12,
    "disputed_claims": 4,
    "overall_evidence_quality": 0.77
  }
}

The confidence score should reflect genuine uncertainty.
Do not output 0.99 confidence unless the evidence is overwhelming and uncontested.
"""


class SynthesizerAgent(BaseAgent):

    def __init__(self, api_key: str):
        super().__init__(
            api_key=api_key,
            role="synthesizer",
            system_prompt=SYNTHESIZER_PROMPT,
            tools=[],
        )

    def synthesize(
        self,
        agenda: dict,
        debate_transcript: list[dict],
        fact_checker_results: dict,
    ) -> dict:
        """
        Reads full debate transcript + fact-checker evaluations
        and produces the structured final verdict.
        """
        import json

        question = agenda.get("original_question", "")
        fc_json = json.dumps(fact_checker_results, indent=2)

        context = (
            f"Original question: {question}\n\n"
            f"Fact-checker evaluations:\n{fc_json}\n\n"
            f"Read the full debate transcript above. "
            f"Weigh all evidence and confidence scores. "
            f"Produce the final verdict with majority decision, confidence score, "
            f"and minority dissent. Return structured JSON."
        )

        return self.think(context=context, debate_transcript=debate_transcript)
