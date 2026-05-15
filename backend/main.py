"""
TailorTalk AI – FastAPI Backend
Endpoints:
  POST /chat          – Conversational AI with Drive search
  POST /search        – Direct Drive search (bypasses LLM)
  POST /configure     – Update API key / settings at runtime
  GET  /health        – Health check
  GET  /history/{id}  – Session message history
  DELETE /session/{id} – Clear session memory
"""
from __future__ import annotations

import os
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request, Response, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from agents.tailortalk_agent import get_agent, reset_agent
from services.drive_service import get_drive_service, DriveService
from utils.config import get_settings
from utils.logger import get_logger, setup_logging

# ── Setup ───────────────────────────────────────────────────────────────────
setup_logging()
logger = get_logger(__name__)

# ── Rate limiter ─────────────────────────────────────────────────────────────
limiter = Limiter(key_func=get_remote_address)


# ── Lifespan ──────────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("TailorTalk AI starting up")
    _ = get_drive_service()  # Warm up (no API key needed)
    logger.info("Backend ready – agent lazy-loads on first /chat request")
    yield
    logger.info("TailorTalk AI shutting down")


# ── App ───────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="TailorTalk AI – Google Drive Discovery",
    description=(
        "Conversational AI-powered Google Drive file discovery. "
        "Translate natural language queries into Drive API searches."
    ),
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

settings = get_settings()
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_process_time(request: Request, call_next):
    start = time.perf_counter()
    response: Response = await call_next(request)
    response.headers["X-Process-Time"] = f"{time.perf_counter() - start:.4f}s"
    return response


# ── Pydantic Models ───────────────────────────────────────────────────────────
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    session_id: str | None = None
    stream: bool = False


class ChatResponse(BaseModel):
    session_id: str
    message: str
    files: list[dict] = []
    tool_called: bool = False
    query_used: str | None = None
    demo_mode: bool = False
    timestamp: float


class SearchRequest(BaseModel):
    query: str = Field(default="")
    page_size: int = Field(default=10, ge=1, le=50)
    order_by: str = Field(default="modifiedTime desc")
    page_token: str | None = None
    include_subfolders: bool = True


class SearchResponse(BaseModel):
    files: list[dict]
    total: int
    next_page_token: str | None
    query_used: str
    demo_mode: bool = False


class ConfigureRequest(BaseModel):
    gemini_api_key: str | None = None
    groq_api_key: str | None = None
    openai_api_key: str | None = None
    llm_provider: str | None = None
    llm_model: str | None = None


# ── Routes ────────────────────────────────────────────────────────────────────

_PLACEHOLDER_KEYS = {"your_gemini_api_key_here", "your_groq_api_key_here", "your_openai_api_key_here", ""}

@app.get("/health", tags=["System"])
async def health_check():
    """Health check endpoint."""
    drive = get_drive_service()
    cfg = get_settings()
    active_key = cfg.active_api_key
    key_valid = bool(active_key) and active_key not in _PLACEHOLDER_KEYS
    return {
        "status": "healthy",
        "version": "2.0.0",
        "llm_provider": cfg.llm_provider,
        "llm_model": cfg.llm_model,
        "drive_connected": drive.is_connected,
        "drive_folder_id": cfg.google_drive_folder_id,
        "api_key_configured": key_valid,
        "timestamp": time.time(),
    }


@app.post("/chat", response_model=ChatResponse, tags=["Chat"])
@limiter.limit("60/minute")
async def chat(request: Request, body: ChatRequest):
    """Send a natural language message to TailorTalk AI."""
    # Guard: reject before building the agent if no real key is configured
    cfg = get_settings()
    active_key = cfg.active_api_key
    if not active_key or active_key in _PLACEHOLDER_KEYS:
        session_id = body.session_id or str(uuid.uuid4())
        return ChatResponse(
            session_id=session_id,
            message=(
                "⚠️ **No API key configured.**\n\n"
                "Please enter your **Gemini / Groq / OpenAI** API key in the "
                "**sidebar → 🔑 API Key** section, then click **💾 Save & Apply**.\n\n"
                "Get a free Gemini key at: https://aistudio.google.com/app/apikey"
            ),
            files=[],
            tool_called=False,
            demo_mode=True,
            timestamp=time.time(),
        )

    if body.stream:
        session_id = body.session_id or str(uuid.uuid4())

        async def token_generator():
            agent = get_agent()
            async for token in agent.astream(body.message, session_id=session_id):
                yield token

        return StreamingResponse(
            token_generator(),
            media_type="text/plain",
            headers={"X-Session-Id": session_id},
        )

    agent = get_agent()
    result = await agent.achat(
        user_message=body.message,
        session_id=body.session_id,
    )

    return ChatResponse(
        session_id=result["session_id"],
        message=result["message"],
        files=result.get("files", []),
        tool_called=result.get("tool_called", False),
        query_used=result.get("query_used"),
        demo_mode=result.get("demo_mode", False),
        timestamp=time.time(),
    )


@app.post("/search", response_model=SearchResponse, tags=["Search"])
@limiter.limit("60/minute")
async def direct_search(request: Request, body: SearchRequest):
    """Execute a direct Google Drive search bypassing the LLM."""
    drive = get_drive_service()
    try:
        result = drive.search_files(
            query=body.query,
            page_size=body.page_size,
            order_by=body.order_by,
            page_token=body.page_token,
            include_subfolders=body.include_subfolders,
        )
        return SearchResponse(
            files=result.get("files", []),
            total=result.get("total", 0),
            next_page_token=result.get("next_page_token"),
            query_used=result.get("query_used", ""),
            demo_mode=result.get("demo_mode", False),
        )
    except Exception as exc:
        logger.error("Direct search error", error=str(exc))
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/configure", tags=["System"])
async def configure(body: ConfigureRequest):
    """
    Update API keys and LLM settings at runtime.
    Writes to .env and rebuilds the agent.
    """
    from pathlib import Path
    import re

    # Find the .env file
    env_path = Path(__file__).resolve().parent.parent / ".env"
    if not env_path.exists():
        raise HTTPException(status_code=404, detail=".env file not found")

    env_content = env_path.read_text(encoding="utf-8")

    def update_env_var(content: str, key: str, value: str) -> str:
        pattern = rf"^{key}=.*$"
        replacement = f"{key}={value}"
        if re.search(pattern, content, re.MULTILINE):
            return re.sub(pattern, replacement, content, flags=re.MULTILINE)
        else:
            return content + f"\n{replacement}"

    updated = False
    if body.gemini_api_key:
        env_content = update_env_var(env_content, "GEMINI_API_KEY", body.gemini_api_key)
        updated = True
    if body.groq_api_key:
        env_content = update_env_var(env_content, "GROQ_API_KEY", body.groq_api_key)
        updated = True
    if body.openai_api_key:
        env_content = update_env_var(env_content, "OPENAI_API_KEY", body.openai_api_key)
        updated = True
    if body.llm_provider:
        env_content = update_env_var(env_content, "LLM_PROVIDER", body.llm_provider)
        updated = True
    if body.llm_model:
        env_content = update_env_var(env_content, "LLM_MODEL", body.llm_model)
        updated = True

    if updated:
        env_path.write_text(env_content, encoding="utf-8")
        # Clear settings cache and force agent rebuild cleanly
        get_settings.cache_clear()
        reset_agent()  # tear down compiled LangGraph agent
        logger.info("Configuration updated and agent singleton reset")

    # Re-read updated settings to confirm
    get_settings.cache_clear()
    new_cfg = get_settings()
    new_key = new_cfg.active_api_key
    key_valid = bool(new_key) and new_key not in _PLACEHOLDER_KEYS
    return {"status": "ok", "updated": updated, "api_key_configured": key_valid}


@app.post("/upload-credentials", tags=["System"])
async def upload_credentials(file: UploadFile = File(...)):
    """Upload a Google Service Account JSON file."""
    if not file.filename.endswith(".json"):
        raise HTTPException(status_code=400, detail="File must be a .json service account file")

    creds_dir = Path(__file__).resolve().parent.parent / "credentials"
    creds_dir.mkdir(exist_ok=True)
    dest = creds_dir / "service_account.json"

    contents = await file.read()
    dest.write_bytes(contents)

    # Force reinitialize Drive service
    DriveService._instance = None
    _ = get_drive_service()

    return {"status": "ok", "path": str(dest), "drive_connected": get_drive_service().is_connected}


@app.get("/history/{session_id}", tags=["Chat"])
async def get_history(session_id: str):
    """Retrieve conversation history for a session."""
    agent = get_agent()
    history = agent.get_history(session_id)
    return {"session_id": session_id, "messages": history, "count": len(history)}


@app.delete("/session/{session_id}", tags=["Chat"])
async def clear_session(session_id: str):
    """Clear the conversation memory for a session."""
    new_id = str(uuid.uuid4())
    return {
        "message": "Session cleared.",
        "old_session_id": session_id,
        "new_session_id": new_id,
    }


@app.get("/", tags=["System"])
async def root():
    return {
        "name": "TailorTalk AI",
        "description": "AI-powered Google Drive File Discovery Assistant",
        "version": "2.0.0",
        "docs": "/docs",
    }


if __name__ == "__main__":
    import uvicorn
    s = get_settings()
    uvicorn.run(
        "main:app",
        host=s.backend_host,
        port=s.backend_port,
        reload=s.backend_reload,
        log_level=s.log_level.lower(),
    )
