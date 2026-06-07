"""
DebateForge — BaseAgent
All five agents inherit from this class.
"""
import json
import time
from typing import Any, Generator
import httpx


class BaseAgent:
    """
    Abstract base for all DebateForge agents.
    Each agent has a role, a system prompt, optional tools,
    and a think() method that calls the Qwen Cloud API.
    """

    MODEL = "qwen-max"
    API_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"

    def __init__(self, api_key: str, role: str, system_prompt: str, tools: list = None):
        self.api_key = api_key
        self.role = role
        self.system_prompt = system_prompt
        self.tools = tools or []

    # ------------------------------------------------------------------
    # Core think() — sends context to Qwen and returns structured output
    # ------------------------------------------------------------------
    def think(self, context: str, debate_transcript: list[dict] = None) -> dict:
        """
        Main reasoning call. Builds messages array from system prompt,
        optional debate transcript, and current context, then calls Qwen.

        Returns a structured dict with role, claims, position, rebuttal_to.
        """
        messages = [{"role": "system", "content": self.system_prompt}]

        if debate_transcript:
            transcript_text = self._format_transcript(debate_transcript)
            messages.append({
                "role": "user",
                "content": f"Current debate transcript:\n{transcript_text}"
            })

        messages.append({"role": "user", "content": context})

        payload: dict[str, Any] = {
            "model": self.MODEL,
            "messages": messages,
            "max_tokens": 2048,
            "temperature": 0.7,
        }

        if self.tools:
            payload["tools"] = self.tools

        response = self._call_api(payload)
        return self._parse_response(response)

    # ------------------------------------------------------------------
    # Streaming version — yields tokens for SSE
    # ------------------------------------------------------------------
    def think_stream(
        self, context: str, debate_transcript: list[dict] = None
    ) -> Generator[str, None, None]:
        """Generator that yields raw token strings for SSE streaming."""
        messages = [{"role": "system", "content": self.system_prompt}]
        if debate_transcript:
            messages.append({
                "role": "user",
                "content": self._format_transcript(debate_transcript)
            })
        messages.append({"role": "user", "content": context})

        payload: dict[str, Any] = {
            "model": self.MODEL,
            "messages": messages,
            "max_tokens": 2048,
            "temperature": 0.7,
            "stream": True,
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        with httpx.stream("POST", self.API_URL, json=payload, headers=headers, timeout=60) as r:
            for line in r.iter_lines():
                if line.startswith("data:"):
                    data = line[5:].strip()
                    if data == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data)
                        delta = chunk["choices"][0]["delta"].get("content", "")
                        if delta:
                            yield delta
                    except (json.JSONDecodeError, KeyError):
                        continue

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _call_api(self, payload: dict) -> dict:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        for attempt in range(3):
            try:
                resp = httpx.post(
                    self.API_URL, json=payload, headers=headers, timeout=60
                )
                resp.raise_for_status()
                return resp.json()
            except httpx.HTTPStatusError:
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)
        return {}

    def _parse_response(self, response: dict) -> dict:
        """
        Extracts content from the Qwen API response.
        Handles both text and tool_use content blocks.
        """
        try:
            message = response["choices"][0]["message"]
            content = message.get("content", "")

            # Try to parse JSON if the agent was prompted to return structured output
            try:
                return json.loads(content)
            except (json.JSONDecodeError, TypeError):
                return {
                    "role": self.role,
                    "content": content,
                    "claims": [],
                    "position": "neutral",
                    "rebuttal_to": [],
                }
        except (KeyError, IndexError):
            return {
                "role": self.role,
                "content": "",
                "claims": [],
                "position": "neutral",
            }

    def _format_transcript(self, transcript: list[dict]) -> str:
        lines = []
        for entry in transcript:
            agent_role = entry.get("role", "unknown").upper()
            content = entry.get("content", "")
            lines.append(f"[{agent_role}]: {content}")
        return "\n\n".join(lines)
