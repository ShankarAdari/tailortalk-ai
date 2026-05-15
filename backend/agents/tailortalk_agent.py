"""
TailorTalk AI – LangGraph Agent
ReAct-style conversational agent with:
  - DriveSearchTool (function/tool calling)
  - MemorySaver for multi-turn conversation memory
  - Dynamic system prompt with current date
  - Support for runtime API key injection
"""
from __future__ import annotations

import uuid
from typing import Any, AsyncIterator

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage

from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import create_react_agent

from prompts.system_prompt import get_system_prompt
from tools.drive_search_tool import get_drive_search_tool
from utils.config import get_settings
from utils.logger import get_logger

logger = get_logger(__name__)


def _build_llm(api_key: str | None = None):
    """Instantiate the LLM based on the configured provider."""
    # Clear settings cache to pick up any runtime changes
    get_settings.cache_clear()
    settings = get_settings()
    provider = settings.llm_provider
    model = settings.llm_model

    # Allow runtime override
    active_key = api_key or settings.active_api_key

    if not active_key:
        raise ValueError(
            f"No API key configured for provider '{provider}'. "
            "Please set the key in your .env file or enter it in the sidebar."
        )

    if provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI
        kwargs: dict = {
            "model": model,
            "google_api_key": active_key,
            "temperature": 0.1,
        }
        # Thinking models (gemini-2.5-*, gemini-3.*) require thinking_budget=0
        # to disable CoT tokens — otherwise LangGraph's ReAct agent gets empty
        # responses and raises "model output must contain text or tool calls".
        # Also do NOT use convert_system_message_to_human with these models.
        if any(x in model for x in ["2.5", "3.", "thinking"]):
            kwargs["temperature"] = 1  # required for thinking models
            kwargs["model_kwargs"] = {
                "generation_config": {
                    "thinking_config": {"thinking_budget": 0}
                }
            }
        else:
            kwargs["convert_system_message_to_human"] = True

        return ChatGoogleGenerativeAI(**kwargs)
    elif provider == "groq":
        from langchain_groq import ChatGroq
        return ChatGroq(
            model=model,
            groq_api_key=active_key,
            temperature=0.1,
        )
    elif provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=model,
            api_key=active_key,
            temperature=0.1,
        )
    else:
        raise ValueError(f"Unsupported LLM provider: {provider}")


class TailorTalkAgent:
    """
    LangGraph ReAct agent for Google Drive file discovery.
    Uses MemorySaver for per-session conversation history.
    """

    _instance: "TailorTalkAgent | None" = None

    def __new__(cls) -> "TailorTalkAgent":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        if self._initialized:
            return
        self._memory = MemorySaver()
        self._agent = None
        self._initialized = True

    def _get_or_build_agent(self, api_key: str | None = None):
        """Lazy-build the agent on first use."""
        if self._agent is None:
            logger.info("Building TailorTalk LangGraph agent")
            try:
                llm = _build_llm(api_key)
                tools = [get_drive_search_tool()]
                system_prompt = get_system_prompt()
                self._agent = create_react_agent(
                    model=llm,
                    tools=tools,
                    checkpointer=self._memory,
                    prompt=system_prompt,
                )
                logger.info("Agent ready", provider=get_settings().llm_provider)
            except Exception as exc:
                self._agent = None  # ensure next call retries
                raise exc
        return self._agent

    def rebuild(self, api_key: str | None = None) -> None:
        """Force rebuild the agent (e.g., after API key change)."""
        self._agent = None
        get_settings.cache_clear()
        self._get_or_build_agent(api_key)

    # ── Public methods ──────────────────────────────────────────────────────

    def chat(self, user_message: str, session_id: str | None = None) -> dict[str, Any]:
        """Synchronous chat invocation."""
        session_id = session_id or str(uuid.uuid4())
        config = {"configurable": {"thread_id": session_id}}
        logger.info("Agent chat", session_id=session_id[:8])

        try:
            agent = self._get_or_build_agent()
            result = agent.invoke(
                {"messages": [HumanMessage(content=user_message)]},
                config=config,
            )
            return self._parse_result(result, session_id)
        except Exception as exc:
            logger.error("Agent chat error", error=str(exc))
            return self._error_response(session_id, exc)

    async def achat(self, user_message: str, session_id: str | None = None) -> dict[str, Any]:
        """Async chat invocation with retry for rate-limit errors."""
        session_id = session_id or str(uuid.uuid4())
        config = {"configurable": {"thread_id": session_id}}

        max_retries = 3
        for attempt in range(max_retries):
            try:
                agent = self._get_or_build_agent()
                result = await agent.ainvoke(
                    {"messages": [HumanMessage(content=user_message)]},
                    config=config,
                )
                return self._parse_result(result, session_id)
            except Exception as exc:
                err = str(exc)
                is_rate_limit = "RESOURCE_EXHAUSTED" in err or "429" in err
                is_last = attempt == max_retries - 1
                if is_rate_limit and not is_last:
                    import asyncio
                    wait = 15 * (attempt + 1)
                    logger.warning(f"Rate limit hit, retrying in {wait}s (attempt {attempt+1}/{max_retries})")
                    await asyncio.sleep(wait)
                    continue
                logger.error("Agent achat error", error=err)
                return self._error_response(session_id, exc)

    async def astream(self, user_message: str, session_id: str | None = None) -> AsyncIterator[str]:
        """Stream tokens from the agent response."""
        session_id = session_id or str(uuid.uuid4())
        config = {"configurable": {"thread_id": session_id}}

        try:
            agent = self._get_or_build_agent()
            async for event in agent.astream_events(
                {"messages": [HumanMessage(content=user_message)]},
                config=config,
                version="v2",
            ):
                kind = event.get("event", "")
                if kind == "on_chat_model_stream":
                    chunk = event["data"].get("chunk")
                    if chunk and hasattr(chunk, "content") and chunk.content:
                        if isinstance(chunk.content, str):
                            yield chunk.content
                        elif isinstance(chunk.content, list):
                            for part in chunk.content:
                                if isinstance(part, dict) and part.get("type") == "text":
                                    yield part.get("text", "")
        except Exception as exc:
            yield f"\n\n⚠️ Streaming error: {exc}"

    def get_history(self, session_id: str) -> list[dict]:
        """Return the message history for a session."""
        if self._agent is None:
            return []
        config = {"configurable": {"thread_id": session_id}}
        try:
            state = self._agent.get_state(config)
            messages = state.values.get("messages", [])
            history = []
            for msg in messages:
                if isinstance(msg, HumanMessage):
                    history.append({"role": "user", "content": str(msg.content)})
                elif isinstance(msg, AIMessage):
                    content = msg.content
                    if isinstance(content, list):
                        text_parts = [
                            c.get("text", "") for c in content
                            if isinstance(c, dict) and c.get("type") == "text"
                        ]
                        content = " ".join(text_parts)
                    if content:
                        history.append({"role": "assistant", "content": str(content)})
            return history
        except Exception:
            return []

    # ── Internal helpers ────────────────────────────────────────────────────

    @staticmethod
    def _parse_result(result: dict, session_id: str) -> dict[str, Any]:
        """Extract AI message text and file data from agent result."""
        messages = result.get("messages", [])

        ai_text = ""
        for msg in reversed(messages):
            if isinstance(msg, AIMessage):
                content = msg.content
                if isinstance(content, list):
                    text_parts = [
                        c.get("text", "")
                        for c in content
                        if isinstance(c, dict) and c.get("type") == "text"
                    ]
                    ai_text = " ".join(text_parts).strip()
                elif isinstance(content, str):
                    ai_text = content.strip()
                if ai_text:
                    break

        files: list[dict] = []
        query_used: str | None = None
        tool_called = False
        demo_mode = False

        for msg in messages:
            if isinstance(msg, ToolMessage):
                tool_called = True
                try:
                    import json
                    tool_content = msg.content
                    if isinstance(tool_content, str):
                        data = json.loads(tool_content)
                    elif isinstance(tool_content, dict):
                        data = tool_content
                    else:
                        continue
                    if isinstance(data, dict):
                        files.extend(data.get("files", []))
                        if not query_used:
                            query_used = data.get("query_used")
                        if data.get("demo_mode"):
                            demo_mode = True
                except Exception:
                    pass

        return {
            "session_id": session_id,
            "message": ai_text or "I processed your request but couldn't generate a response.",
            "files": files,
            "tool_called": tool_called,
            "query_used": query_used,
            "demo_mode": demo_mode,
        }

    @staticmethod
    def _error_response(session_id: str, exc: Exception) -> dict[str, Any]:
        error_str = str(exc)
        if "API_KEY" in error_str.upper() or "api key" in error_str.lower() or "invalid" in error_str.lower():
            msg = (
                "⚠️ **API Key Issue**: Your Gemini/LLM API key appears to be missing or invalid.\n\n"
                "Please enter your API key in the **sidebar → Configuration** section, then try again.\n\n"
                "Get a free Gemini key at: https://aistudio.google.com/app/apikey"
            )
        elif "quota" in error_str.lower():
            msg = "⚠️ **Rate limit reached**. Please wait a moment and try again."
        else:
            msg = (
                f"⚠️ **Error**: `{type(exc).__name__}`. \n\n"
                "Please verify your API key and backend configuration, then try again."
            )
        return {
            "session_id": session_id,
            "message": msg,
            "files": [],
            "tool_called": False,
            "query_used": None,
            "error": str(exc),
        }


# Module-level holder — using a dict so resetting it from main.py works reliably
_AGENT_HOLDER: dict[str, "TailorTalkAgent | None"] = {"instance": None}

_PLACEHOLDER_KEYS = {
    "your_gemini_api_key_here",
    "your_groq_api_key_here",
    "your_openai_api_key_here",
    "",
}


def get_agent() -> "TailorTalkAgent":
    """Return the singleton agent instance (lazy-created)."""
    if _AGENT_HOLDER["instance"] is None:
        _AGENT_HOLDER["instance"] = TailorTalkAgent()
    return _AGENT_HOLDER["instance"]


def reset_agent() -> None:
    """Destroy the singleton so the next get_agent() call rebuilds from scratch."""
    if _AGENT_HOLDER["instance"] is not None:
        # Kill the internal compiled agent too
        _AGENT_HOLDER["instance"]._agent = None
    _AGENT_HOLDER["instance"] = None
