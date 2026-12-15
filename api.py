from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from datasentinel_core.tools import CHECKS, run_check
from datasentinel_core.fixes import propose_fix
from datasentinel_core.agent import run_agent

app = FastAPI(title="DataSentinel", description="AI data reliability agent")


class AskRequest(BaseModel):
    question: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/checks")
def all_checks():
    """Run every check (no LLM, fast and free)."""
    return [run_check(name) for name in CHECKS]


@app.get("/checks/{name}/fix")
def get_fix(name: str):
    """Show the proposed fix for a check. Never applies it."""
    if name not in CHECKS:
        raise HTTPException(404, f"Unknown check: {name}")
    return propose_fix(name)


@app.post("/ask")
def ask(req: AskRequest):
    """Ask the AI agent a question about data quality."""
    return {"question": req.question, "report": run_agent(req.question)}
