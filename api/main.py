"""
DebateForge — FastAPI Application
Main entry point. Registers all routes and middleware.
Deployed on Alibaba Cloud ECS.
"""
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.routes.debate import router as debate_router
from api.routes.health import router as health_router

app = FastAPI(
    title="DebateForge API",
    description=(
        "Adversarial multi-agent reasoning engine. "
        "Built for Qwen Cloud Global AI Hackathon 2025 — Track 3: Agent Society."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS — allow React frontend from OSS CDN and local dev
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        os.getenv("FRONTEND_URL", "https://debateforge.oss-ap-southeast-1.aliyuncs.com"),
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router, prefix="/health", tags=["health"])
app.include_router(debate_router, prefix="/api/v1", tags=["debate"])


@app.get("/")
async def root():
    return {
        "name": "DebateForge",
        "version": "1.0.0",
        "description": "Adversarial multi-agent reasoning engine",
        "track": "Track 3: Agent Society",
        "hackathon": "Qwen Cloud Global AI Hackathon 2025",
        "docs": "/docs",
    }
