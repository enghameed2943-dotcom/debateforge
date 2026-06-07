"""
DebateForge — Benchmark Script
Compares DebateForge vs single Qwen call on standardized questions.
Produces the accuracy improvement data required by hackathon judges.

Run: python tests/run_benchmark.py
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from agents.base_agent import BaseAgent
from api.debate_engine import DebateEngine

BENCHMARK_QUESTIONS = [
    # Business domain
    {"id": "b1", "domain": "business", "question": "Should a Pakistani SaaS startup expand to UAE or Saudi Arabia first?"},
    {"id": "b2", "domain": "business", "question": "Is it better to raise seed funding before or after product-market fit?"},
    {"id": "b3", "domain": "business", "question": "Should a B2B startup focus on enterprise or SMB customers first?"},
    # Technical domain
    {"id": "t1", "domain": "technical", "question": "Should a high-traffic web app use PostgreSQL or MongoDB as primary database?"},
    {"id": "t2", "domain": "technical", "question": "Is microservices or monolith architecture better for a 5-person engineering team?"},
    {"id": "t3", "domain": "technical", "question": "Should a new ML project use PyTorch or TensorFlow in 2025?"},
    # Medical/health domain
    {"id": "m1", "domain": "medical", "question": "Is intermittent fasting more effective than caloric restriction for weight loss?"},
    {"id": "m2", "domain": "medical", "question": "Is remote work beneficial or harmful for long-term mental health?"},
    # General reasoning
    {"id": "g1", "domain": "general", "question": "Is nuclear energy the best solution for the global energy transition?"},
    {"id": "g2", "domain": "general", "question": "Does social media do more harm than good to society?"},
]


SINGLE_AGENT_PROMPT = """
Answer the following question as accurately and completely as possible.
Provide a clear answer, supporting arguments, and any important caveats.
"""


def run_single_agent(question: str, api_key: str) -> dict:
    """Baseline: single Qwen call, no debate."""
    agent = BaseAgent(
        api_key=api_key,
        role="single_agent",
        system_prompt=SINGLE_AGENT_PROMPT,
    )
    start = time.time()
    result = agent.think(question)
    return {
        "response": result,
        "latency_seconds": round(time.time() - start, 2),
        "method": "single_agent",
    }


def run_debateforge(question: str, domain: str, api_key: str) -> dict:
    """DebateForge: full adversarial multi-agent debate."""
    engine = DebateEngine(api_key=api_key)
    start = time.time()
    result = engine.run(question=question, domain=domain, rounds=2)
    return {
        "response": result,
        "latency_seconds": round(time.time() - start, 2),
        "method": "debateforge",
    }


def run_benchmark(api_key: str, output_path: str = "tests/benchmark_results.json"):
    """
    Runs all benchmark questions through both methods.
    Saves results for human evaluation.
    """
    print(f"Running benchmark on {len(BENCHMARK_QUESTIONS)} questions...")
    results = []

    for i, item in enumerate(BENCHMARK_QUESTIONS):
        print(f"\n[{i+1}/{len(BENCHMARK_QUESTIONS)}] {item['id']}: {item['question'][:60]}...")

        # Single agent baseline
        print("  Running single agent...")
        try:
            single = run_single_agent(item["question"], api_key)
        except Exception as e:
            single = {"error": str(e), "method": "single_agent"}

        # DebateForge
        print("  Running DebateForge...")
        try:
            debate = run_debateforge(item["question"], item["domain"], api_key)
        except Exception as e:
            debate = {"error": str(e), "method": "debateforge"}

        results.append({
            "id": item["id"],
            "domain": item["domain"],
            "question": item["question"],
            "single_agent": single,
            "debateforge": debate,
            "human_scores": {
                "single_agent_accuracy": None,    # Fill after human review
                "debateforge_accuracy": None,
                "single_agent_nuance": None,
                "debateforge_nuance": None,
                "single_agent_edge_cases": None,
                "debateforge_edge_cases": None,
            }
        })

        # Rate limit pause
        time.sleep(1)

    # Save results
    with open(output_path, "w") as f:
        json.dump({
            "benchmark_version": "1.0",
            "total_questions": len(BENCHMARK_QUESTIONS),
            "results": results,
        }, f, indent=2)

    print(f"\nBenchmark complete. Results saved to {output_path}")
    print("Next step: have human evaluators score each result and fill in human_scores.")
    return results


if __name__ == "__main__":
    api_key = os.getenv("QWEN_API_KEY", "")
    if not api_key:
        print("ERROR: Set QWEN_API_KEY environment variable before running benchmark.")
        sys.exit(1)
    run_benchmark(api_key)
