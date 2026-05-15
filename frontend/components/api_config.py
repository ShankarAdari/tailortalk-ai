"""
TailorTalk AI – API Key Manager component
Renders an API key entry form in the sidebar when no key is configured.
"""
from __future__ import annotations
import streamlit as st
import httpx


def render_api_key_section(backend_url: str) -> bool:
    """
    Render API key config section. Returns True if backend is reachable + healthy.
    """
    st.markdown("**🔑 API Key**")

    # Check backend health first
    try:
        r = httpx.get(f"{backend_url}/health", timeout=4)
        health = r.json()
        if health.get("status") == "healthy":
            provider = health.get("llm_provider", "?")
            model = health.get("llm_model", "?")
            drive = health.get("drive_connected", False)
            st.success(f"✅ Backend connected")
            st.caption(f"LLM: `{provider}` / `{model}`")
            st.caption(f"Drive: {'✅ Live' if drive else '⚠️ Demo mode'}")
            if not drive:
                st.info(
                    "📂 Running in **demo mode** — add `credentials/service_account.json` "
                    "to enable real Drive search.",
                    icon="ℹ️",
                )
            return True
        else:
            st.warning("⚠️ Backend unhealthy")
            return False
    except Exception:
        st.error("❌ Backend offline")
        st.caption(f"Expected at: `{backend_url}`")
        st.caption("Run `start.bat` to launch both servers.")
        return False
