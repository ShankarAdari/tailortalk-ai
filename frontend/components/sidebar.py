"""
TailorTalk AI – Sidebar Component
Includes: API key config, service account upload, health status, quick searches.
"""
from __future__ import annotations
import uuid
import streamlit as st
import httpx


def _post_configure(backend_url: str, payload: dict) -> bool:
    try:
        r = httpx.post(f"{backend_url}/configure", json=payload, timeout=10)
        return r.status_code == 200
    except Exception:
        return False


def render_sidebar(default_backend: str) -> dict:
    with st.sidebar:
        # ── Brand ──────────────────────────────────────────────
        st.markdown("""
        <div style="padding:.5rem 0 1.2rem;text-align:center;">
          <div style="font-family:'Bebas Neue',sans-serif;font-size:2.2rem;letter-spacing:5px;
            background:linear-gradient(135deg,#c9a84c,#f0d080,#c9a84c);background-size:200% auto;
            -webkit-background-clip:text;-webkit-text-fill-color:transparent;
            animation:goldShimmer 3s linear infinite;">TailorTalk</div>
          <div style="font-family:'Playfair Display',serif;font-style:italic;
            font-size:1rem;color:#c9a84c;margin-top:-.3rem;">AI</div>
          <div style="font-size:.6rem;letter-spacing:3px;text-transform:uppercase;
            color:rgba(201,168,76,.4);margin-top:.4rem;">Drive Discovery Assistant</div>
        </div>
        <style>
          @keyframes goldShimmer { to { background-position:200% center; } }
          @import url('https://fonts.googleapis.com/css2?family=Bebas+Neue&family=Playfair+Display:ital,wght@1,900&display=swap');
        </style>
        <hr style="border-color:rgba(201,168,76,.12);margin-bottom:1rem;"/>
        """, unsafe_allow_html=True)

        # ── Backend URL ────────────────────────────────────────
        _hdr("⚙️ Connection")
        backend_url = st.text_input(
            "Backend URL", value=default_backend,
            key="backend_url_input", label_visibility="collapsed",
            help="FastAPI backend URL"
        )

        # Health check
        health = {}
        drive_ok = False
        api_key_ok = False
        backend_online = False
        try:
            r = httpx.get(f"{backend_url}/health", timeout=3)
            if r.status_code == 200:
                health = r.json()
                backend_online = health.get("status") == "healthy"
                drive_ok = health.get("drive_connected", False)
                api_key_ok = health.get("api_key_configured", False)
        except Exception:
            pass

        if backend_online:
            drive_badge = "🟢 Drive: Live" if drive_ok else "🟡 Drive: Demo mode"
            key_badge = "🔑 API Key: ✅" if api_key_ok else "🔑 API Key: ❌ Missing"
            st.markdown(f"""
            <div style="background:rgba(201,168,76,.06);border:1px solid rgba(201,168,76,.2);
              border-radius:10px;padding:.6rem .9rem;font-size:.72rem;letter-spacing:1px;margin-bottom:.5rem;">
              <div style="color:#c9a84c;font-weight:700;">✅ Backend Online</div>
              <div style="color:rgba(248,248,255,.4);margin-top:.2rem;">
                {health.get('llm_provider','?')} · {health.get('llm_model','?')}
              </div>
              <div style="color:{'#c9a84c' if drive_ok else 'rgba(248,248,255,.4)'};margin-top:.15rem;">{drive_badge}</div>
              <div style="color:{'#c9a84c' if api_key_ok else '#f08080'};margin-top:.15rem;">{key_badge}</div>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown("""
            <div style="background:rgba(255,60,60,.06);border:1px solid rgba(255,60,60,.2);
              border-radius:10px;padding:.6rem .9rem;font-size:.72rem;color:rgba(255,120,120,.8);">
              ❌ Backend offline — run <code>start.bat</code>
            </div>
            """, unsafe_allow_html=True)

        _sep()

        # ── API Key Configuration ───────────────────────────────
        _hdr("🔑 API Key")
        if not api_key_ok:
            st.markdown("""
            <div style="font-size:.72rem;color:rgba(255,180,60,.8);margin-bottom:.5rem;
              background:rgba(255,140,0,.08);border:1px solid rgba(255,140,0,.25);
              border-radius:8px;padding:.5rem .7rem;">
              ⚠️ No API key configured. Enter your Gemini key below.
            </div>
            """, unsafe_allow_html=True)

        provider_options = ["gemini", "groq", "openai"]
        current_provider = health.get("llm_provider", "gemini")
        try:
            provider_idx = provider_options.index(current_provider)
        except ValueError:
            provider_idx = 0

        provider = st.selectbox(
            "LLM Provider", provider_options,
            index=provider_idx, key="llm_provider_sel"
        )

        key_label = {"gemini": "Gemini API Key", "groq": "Groq API Key", "openai": "OpenAI API Key"}[provider]
        key_help = {
            "gemini": "Get free key: aistudio.google.com/app/apikey",
            "groq": "Get free key: console.groq.com",
            "openai": "Get key: platform.openai.com/api-keys",
        }[provider]
        api_key_input = st.text_input(
            key_label, type="password", key="api_key_input",
            placeholder="Paste your API key here…", help=key_help
        )

        model_defaults = {"gemini": "gemini-1.5-flash", "groq": "llama3-8b-8192", "openai": "gpt-4o-mini"}
        model_input = st.text_input(
            "Model", value=model_defaults.get(provider, "gemini-1.5-flash"),
            key="model_input"
        )

        if st.button("💾 Save & Apply", use_container_width=True, key="save_config"):
            if api_key_input.strip():
                payload = {
                    "llm_provider": provider,
                    "llm_model": model_input.strip(),
                    f"{provider}_api_key": api_key_input.strip(),
                }
                ok = _post_configure(backend_url, payload)
                if ok:
                    st.success("✅ Config saved! API key applied.")
                    st.rerun()
                else:
                    st.error("❌ Could not save config. Is backend running?")
            else:
                st.warning("Please enter an API key first.")

        _sep()

        # ── Service Account Upload ──────────────────────────────
        _hdr("📁 Google Drive Credentials")
        if not drive_ok:
            st.markdown("""
            <div style="font-size:.7rem;color:rgba(248,248,255,.4);margin-bottom:.5rem;">
              Upload a <b>Service Account JSON</b> file to enable live Drive search.<br/>
              <a href="https://console.cloud.google.com/iam-admin/serviceaccounts"
                 style="color:#c9a84c;" target="_blank">Create Service Account ↗</a>
            </div>
            """, unsafe_allow_html=True)

        uploaded = st.file_uploader(
            "Service Account JSON", type=["json"],
            key="sa_upload", label_visibility="collapsed"
        )
        if uploaded is not None:
            if st.button("📤 Upload Credentials", use_container_width=True, key="upload_creds"):
                try:
                    r = httpx.post(
                        f"{backend_url}/upload-credentials",
                        files={"file": (uploaded.name, uploaded.getvalue(), "application/json")},
                        timeout=15,
                    )
                    if r.status_code == 200:
                        data = r.json()
                        if data.get("drive_connected"):
                            st.success("✅ Drive connected! Live search enabled.")
                        else:
                            st.warning("⚠️ File uploaded but Drive not connected. Check permissions.")
                        st.rerun()
                    else:
                        st.error(f"❌ Upload failed: {r.text}")
                except Exception as e:
                    st.error(f"❌ Error: {e}")

        if drive_ok:
            folder_id = health.get("drive_folder_id", "")
            st.markdown(f"""
            <div style="font-size:.68rem;color:rgba(201,168,76,.6);margin-top:.3rem;">
              🟢 Connected · Folder: <code style="color:rgba(201,168,76,.8);">{folder_id[:20]}…</code>
            </div>
            """, unsafe_allow_html=True)

        _sep()

        # ── Search Filters ──────────────────────────────────────
        _hdr("🔧 Search Filters")
        max_results = st.slider("Max Results", 5, 50, 10, key="max_results_slider")
        sort_order = st.selectbox(
            "Sort By",
            ["modifiedTime desc", "createdTime desc", "name", "viewedByMeTime desc"],
            key="sort_order_select",
        )

        _sep()

        # ── Quick Searches ──────────────────────────────────────
        _hdr("⚡ Quick Searches")
        quick_map = {
            "📄 Recent PDFs":    "Show me all PDF files",
            "📊 Spreadsheets":   "Find all spreadsheets and Excel files",
            "📝 Reports":        "Find all reports",
            "🖼️ Images":          "Show me image files",
            "📽️ Presentations":  "Find all presentations and slides",
            "🔍 Invoices":       "Show all invoice files",
            "📁 Latest Files":   "Show recently modified files",
            "🔎 Search Inside":  "Find files containing financial data",
        }

        quick_query = None
        cols = st.columns(2)
        for i, (label, query) in enumerate(quick_map.items()):
            with cols[i % 2]:
                if st.button(label, key=f"q_{i}", use_container_width=True):
                    quick_query = query

        _sep()

        # ── Session ─────────────────────────────────────────────
        _hdr("💬 Session")
        sid = st.session_state.get("session_id", "—")
        msg_count = len(st.session_state.get("messages", []))
        st.markdown(f"""
        <div style="font-size:.68rem;color:rgba(248,248,255,.25);letter-spacing:1px;margin-bottom:.5rem;">
          ID: <code style="color:rgba(201,168,76,.5);">{sid[:20]}…</code><br/>
          Messages: {msg_count}
        </div>
        """, unsafe_allow_html=True)

        if st.button("🗑️ New Conversation", use_container_width=True, key="new_convo"):
            st.session_state.messages = []
            st.session_state.session_id = str(uuid.uuid4())
            st.session_state.search_results = []
            st.session_state.total_searches = 0
            st.session_state.files_found = 0
            st.rerun()

        st.markdown("""
        <div style="margin-top:1.5rem;text-align:center;font-size:.6rem;letter-spacing:1.5px;
          color:rgba(201,168,76,.2);text-transform:uppercase;">
          Built with LangGraph + FastAPI<br/>Streamlit · Google Drive API · 2026
        </div>
        """, unsafe_allow_html=True)

    return {
        "backend_url": backend_url,
        "max_results": max_results,
        "sort_order": sort_order,
        "quick_query": quick_query,
    }


def _hdr(text: str):
    st.markdown(f"""
    <div style="font-family:'Bebas Neue',sans-serif;font-size:.95rem;
      letter-spacing:3px;color:rgba(201,168,76,.6);margin:.8rem 0 .5rem;">
      {text}
    </div>
    """, unsafe_allow_html=True)


def _sep():
    st.markdown("<hr style='border-color:rgba(201,168,76,.1);margin:.8rem 0;'/>", unsafe_allow_html=True)
