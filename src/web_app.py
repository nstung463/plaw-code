from __future__ import annotations

from pathlib import Path
from typing import Optional

from fastapi import FastAPI
from pydantic import BaseModel

from core.app import PlawCodeApp


app = FastAPI()
plaw = PlawCodeApp(data_dir=Path(".cache"), workspace_root=Path.cwd())


class RunRequest(BaseModel):
    prompt: str
    session_id: Optional[str] = None


@app.get("/doctor")
async def doctor():
    return {
        "python": __import__("platform").python_version(),
        "data_dir": str(Path.home() / ".plaw-code"),
    }


@app.post("/run")
async def run_prompt(req: RunRequest):
    resolved_session_id, messages, handled = plaw.process_input(
        req.prompt, session_id=req.session_id
    )
    return {
        "session_id": resolved_session_id,
        "handled": handled,
        "messages": [m.model_dump() for m in messages],
    }
