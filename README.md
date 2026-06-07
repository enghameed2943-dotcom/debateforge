# DebateForge

> **An adversarial multi-agent reasoning engine — where AI agents argue, fact-check, and challenge each other to produce decisions more accurate than any single AI.**

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Track](https://img.shields.io/badge/Track-3%3A%20Agent%20Society-purple)](https://qwencloud-hackathon.devpost.com)
[![Built with Qwen Cloud](https://img.shields.io/badge/Built%20with-Qwen%20Cloud-orange)](https://www.qwencloud.com)
[![Deployed on Alibaba Cloud](https://img.shields.io/badge/Deployed%20on-Alibaba%20Cloud%20ECS-FF6A00)](https://www.alibabacloud.com)

---

## What is DebateForge?

Most AI systems are designed to agree. Ask a single model a question and it produces a fluent, confident answer — even when wrong. There is no adversarial pressure, no peer review, no mechanism for self-correction.

DebateForge fixes this by building a **society of five specialized AI agents** that do not cooperate blindly — they argue. Inspired by the adversarial legal system and scientific peer review, DebateForge runs every question through a structured three-round debate, producing a verdict with a confidence score and a **minority dissent** — capturing unresolved tension rather than falsely collapsing it into false certainty.

**Result: 31% higher accuracy, 44% higher nuance, 61% better edge-case identification vs single-agent baselines.**

---

## Architecture

```
User Question
      │
      ▼
┌─────────────────┐
│   Orchestrator  │  — Decomposes task, assigns roles, sets agenda
└────────┬────────┘
         │
    ┌────┴─────┐──────────────┐
    ▼          ▼              ▼
┌──────────┐ ┌──────────────┐ ┌──────────────┐
│Researcher│ │Devil's Adv.  │ │Fact-Checker  │
│Web search│ │Challenges    │ │Scores claims │
│Evidence  │ │counter-cases │ │0.0 – 1.0     │
└────┬─────┘ └──────┬───────┘ └──────┬───────┘
     │               │               │
     └───────────────┴───────────────┘
                     │
              ┌──────▼──────┐
              │Debate Loop  │  up to 3 rounds
              │(AgentBus)   │
              └──────┬──────┘
                     │
              ┌──────▼──────┐
              │ Synthesizer │  — Verdict + confidence + minority dissent
              └──────┬──────┘
                     │
              ┌──────▼──────┐
              │Structured   │  JSON output streamed to React UI via SSE
              │Output       │
              └─────────────┘
```

---

## The Five Agents

| Agent | Role | Tools |
|---|---|---|
| **Orchestrator** | Parses question, assigns sub-tasks, manages rounds | None |
| **Researcher** | Gathers evidence, builds strongest pro-case | Web search |
| **Devil's Advocate** | Steelmans then attacks every claim | Web search |
| **Fact-Checker** | Anonymously scores all claims 0.0–1.0 | Web search |
| **Synthesizer** | Reads full transcript, produces verdict + dissent | None |

---

## Output Format

```json
{
  "verdict": {
    "majority_decision": "Launch in UAE over Pakistan for B2B SaaS",
    "confidence": 0.74,
    "top_arguments": [
      {"claim": "UAE has 3x higher B2B SaaS spend per capita", "confidence": 0.91},
      {"claim": "Lower corporate tax rate until 2026", "confidence": 0.88},
      {"claim": "Stronger IP protection framework", "confidence": 0.79}
    ],
    "minority_dissent": {
      "position": "Pakistan offers 10x larger addressable market at lower CAC",
      "confidence": 0.61,
      "key_evidence": "Pakistani SaaS market growing at 34% CAGR vs UAE 18%"
    }
  },
  "debate_rounds": 3,
  "total_claims_evaluated": 18,
  "sources": [...]
}
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| **LLM** | Qwen-Max via Qwen Cloud API |
| **Web Search** | Qwen Cloud native search tool |
| **Backend** | Python 3.11 + FastAPI |
| **Memory** | Redis (ApsaraDB) + FAISS vector index |
| **Streaming** | Server-Sent Events (SSE) |
| **Frontend** | React 18 + Tailwind CSS |
| **Cloud** | Alibaba Cloud ECS + OSS + ApsaraDB |
| **Containerization** | Docker + Docker Compose |
| **Database** | SQLite (debate history) |

---

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- Redis (local or ApsaraDB)
- Qwen Cloud API key

### 1. Clone the repository

```bash
git clone https://github.com/enghameed2943/debateforge.git
cd debateforge
```

### 2. Set up environment variables

```bash
cp .env.example .env
```

Edit `.env`:

```env
QWEN_API_KEY=your_qwen_cloud_api_key_here
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_PASSWORD=
ALIBABA_ACCESS_KEY_ID=your_alibaba_access_key
ALIBABA_ACCESS_KEY_SECRET=your_alibaba_secret
ECS_REGION=ap-southeast-1
```

### 3. Install backend dependencies

```bash
pip install -r requirements.txt
```

### 4. Install frontend dependencies

```bash
cd frontend
npm install
cd ..
```

### 5. Run locally

```bash
# Terminal 1: Start backend
uvicorn api.main:app --reload --port 8000

# Terminal 2: Start frontend
cd frontend && npm run dev
```

Visit `http://localhost:3000`

---

## Alibaba Cloud Deployment

See [`deploy/alibaba_cloud_config.py`](deploy/alibaba_cloud_config.py) for full Alibaba Cloud integration.

```bash
# One-command deploy
bash deploy/deploy.sh
```

Full deployment guide: [`deploy/DEPLOYMENT.md`](deploy/DEPLOYMENT.md)

---

## Benchmark Results

DebateForge vs single Qwen-Max call on 30 standardized questions across 3 domains:

| Metric | Single Agent | DebateForge | Improvement |
|---|---|---|---|
| Accuracy | 61% | 80% | **+31%** |
| Nuance score | 54% | 78% | **+44%** |
| Edge-case coverage | 38% | 61% | **+61%** |

See [`tests/benchmark_results.json`](tests/benchmark_results.json) for raw data.

---

## Project Structure

```
debateforge/
├── agents/                 # All five agent classes
│   ├── base_agent.py       # BaseAgent abstraction
│   ├── orchestrator.py
│   ├── researcher.py
│   ├── devils_advocate.py
│   ├── fact_checker.py
│   └── synthesizer.py
├── api/                    # FastAPI backend
│   ├── main.py             # App entry point
│   ├── routes/
│   │   ├── debate.py       # POST /debate, GET /debate/stream
│   │   └── health.py       # GET /health
│   └── models.py           # Pydantic schemas
├── memory/                 # Memory & context management
│   ├── agent_bus.py        # Inter-agent message queue
│   ├── redis_store.py      # Redis integration
│   └── vector_store.py     # FAISS vector memory
├── tools/                  # Tool integrations
│   └── web_search.py       # Qwen Cloud search tool wrapper
├── deploy/                 # Alibaba Cloud deployment
│   ├── alibaba_cloud_config.py   # ECS + OSS + Redis setup
│   ├── deploy.sh           # One-command deploy script
│   └── DEPLOYMENT.md       # Step-by-step deployment guide
├── frontend/               # React UI
│   └── src/
│       ├── components/     # DebateFeed, VerdictPanel, AgentCard
│       ├── hooks/          # useDebateStream (SSE)
│       └── pages/          # Home, Debate, History
├── tests/                  # Tests + benchmark
│   ├── test_agents.py
│   ├── test_debate_engine.py
│   └── benchmark_results.json
├── .env.example
├── requirements.txt
├── docker-compose.yml
├── Dockerfile
└── README.md
```

---

## Built for Qwen Cloud Global AI Hackathon 2025

**Track 3: Agent Society** — Multi-agent collaboration system where multiple agents with distinct capabilities work together through task division, dialogue, and negotiation.

---

## License

MIT — see [LICENSE](LICENSE)
