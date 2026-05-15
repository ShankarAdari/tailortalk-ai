"""
TailorTalk AI – Streamlit Frontend
Conversational Google Drive discovery with kinetic typography UI.
"""
from __future__ import annotations
import os, sys, uuid
from pathlib import Path

import httpx
import streamlit as st
import streamlit.components.v1 as components

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

from components.file_card import render_file_grid
from components.sidebar import render_sidebar

# ── Page config ───────────────────────────────────────────────
st.set_page_config(
    page_title="TailorTalk AI – Drive Discovery",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Inject CSS ────────────────────────────────────────────────
css_path = ROOT / "styles" / "theme.css"
if css_path.exists():
    st.markdown(f"<style>{css_path.read_text()}</style>", unsafe_allow_html=True)

# ── GSAP Kinetic Header ───────────────────────────────────────
GSAP_HTML = """<!DOCTYPE html><html><head>
<script src="https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/gsap.min.js"></script>
<link href="https://fonts.googleapis.com/css2?family=Bebas+Neue&family=Inter:wght@300;400&family=Playfair+Display:ital,wght@1,900&display=swap" rel="stylesheet"/>
<style>
*{margin:0;padding:0;box-sizing:border-box;}
body{background:transparent;overflow:hidden;}
canvas{position:fixed;inset:0;pointer-events:none;z-index:0;}
.orb{position:fixed;border-radius:50%;filter:blur(80px);pointer-events:none;z-index:0;}
.o1{width:400px;height:400px;background:rgba(124,58,237,.12);top:-10%;left:-8%;}
.o2{width:320px;height:320px;background:rgba(6,214,240,.08);bottom:0;right:-5%;}
.hero{position:relative;width:100%;padding:2rem 1rem 0.5rem;display:flex;flex-direction:column;align-items:center;z-index:2;}
.badge{display:inline-block;font-family:'Inter',sans-serif;font-size:.58rem;letter-spacing:4px;
  text-transform:uppercase;color:#c9a84c;border:1px solid rgba(201,168,76,.3);
  padding:.3rem .9rem;border-radius:100px;margin-bottom:1rem;opacity:0;}
.title-line{display:block;overflow:hidden;text-align:center;}
.word{display:inline-block;transform:translateY(110%);font-family:'Bebas Neue',sans-serif;
  font-size:clamp(2.5rem,7vw,6rem);line-height:.9;letter-spacing:2px;
  background:linear-gradient(135deg,#f8f8ff 0%,rgba(248,248,255,.7) 100%);
  -webkit-background-clip:text;-webkit-text-fill-color:transparent;}
.gold{font-family:'Playfair Display',serif;font-style:italic;
  font-size:clamp(2rem,5.5vw,5rem);
  background:linear-gradient(135deg,#c9a84c 0%,#f0d080 50%,#c9a84c 100%);
  background-size:200% auto;-webkit-background-clip:text;-webkit-text-fill-color:transparent;
  animation:gs 3.5s linear infinite 2s;}
@keyframes gs{to{background-position:200% center;}}
.sub{font-family:'Inter',sans-serif;font-size:.75rem;letter-spacing:2.5px;text-transform:uppercase;
  color:rgba(248,248,255,.3);margin-top:.6rem;opacity:0;}
</style></head><body>
<canvas id="c"></canvas>
<div class="orb o1" id="o1"></div>
<div class="orb o2" id="o2"></div>
<div class="hero">
  <div class="badge" id="badge">✦ AI-Powered · Google Drive Native · LangGraph Agent</div>
  <div class="title-line">
    <span class="word" id="w1">TAILOR</span>
    <span style="display:inline-block;width:.25em"></span>
    <span class="word" id="w2">TALK</span>
    <span style="display:inline-block;width:.25em"></span>
    <span class="word gold" id="w3">AI</span>
  </div>
  <div class="sub" id="sub">🔮 Conversational Google Drive File Discovery</div>
</div>
<script>
const c=document.getElementById('c'),ctx=c.getContext('2d');
let W=c.width=window.innerWidth,H=c.height=window.innerHeight;
window.addEventListener('resize',()=>{W=c.width=window.innerWidth;H=c.height=window.innerHeight;});
const pts=Array.from({length:25},()=>({
  x:Math.random()*W,y:Math.random()*H,
  vx:(Math.random()-.5)*.35,vy:(Math.random()-.5)*.35,
  r:Math.random()*1.6+.4,a:Math.random(),
  da:(.002+Math.random()*.003)*(Math.random()<.5?1:-1)
}));
function draw(){
  ctx.clearRect(0,0,W,H);
  pts.forEach(p=>{
    p.x+=p.vx;p.y+=p.vy;p.a+=p.da;
    if(p.x<0||p.x>W)p.vx*=-1;if(p.y<0||p.y>H)p.vy*=-1;
    p.a=Math.max(0,Math.min(1,p.a));
    ctx.beginPath();ctx.arc(p.x,p.y,p.r,0,Math.PI*2);
    ctx.fillStyle=`rgba(201,168,76,${p.a*.45})`;ctx.fill();
  });
  requestAnimationFrame(draw);
}draw();
const tl=gsap.timeline({defaults:{ease:'power4.out'}});
tl.to('#badge',{opacity:1,y:0,duration:.8,delay:.2})
  .to('#w1',{y:'0%',duration:1},'-=.4')
  .to('#w2',{y:'0%',duration:1},'-=.8')
  .to('#w3',{y:'0%',duration:1.3,ease:'elastic.out(1,.65)'},'-=.7')
  .to('#sub',{opacity:1,y:0,duration:.7},'-=.4');
['#w1','#w2','#w3'].forEach(s=>{
  const el=document.querySelector(s);if(!el)return;
  el.addEventListener('mousemove',e=>{
    const r=el.getBoundingClientRect();
    const dx=(e.clientX-r.left-r.width/2)*.28,dy=(e.clientY-r.top-r.height/2)*.28;
    gsap.to(el,{x:dx,y:dy,skewX:dx*.07,duration:.3,ease:'power2.out'});
  });
  el.addEventListener('mouseleave',()=>gsap.to(el,{x:0,y:0,skewX:0,duration:.6,ease:'elastic.out(1,.45)'}));
});
document.addEventListener('mousemove',e=>{
  const xP=e.clientX/W-.5,yP=e.clientY/H-.5;
  gsap.to('#o1',{x:xP*45,y:yP*45,duration:1.4});
  gsap.to('#o2',{x:xP*-30,y:yP*-30,duration:1.4});
});
</script></body></html>"""

# ── Constants ─────────────────────────────────────────────────
DEFAULT_BACKEND = os.getenv("BACKEND_URL", "http://localhost:8000")
WELCOME = (
    "👋 Hello! I'm **TailorTalk AI** — your conversational Google Drive discovery assistant.\n\n"
    "I can find **any file** in your Drive using natural language. Try asking me:\n"
    "- *\"Find the financial report from last week\"*\n"
    "- *\"Show me all PDF invoices\"*\n"
    "- *\"Search for spreadsheets with sales data\"*\n"
    "- *\"Find presentations modified this month\"*\n"
    "- *\"Look inside documents for mentions of 'budget'\"*\n\n"
    "💡 **First time?** Enter your API key in the sidebar to get started. What would you like to discover? 🔍"
)

# ── Session state ─────────────────────────────────────────────
for k, v in [
    ("messages", [{"role": "assistant", "content": WELCOME}]),
    ("session_id", str(uuid.uuid4())),
    ("search_results", []),
    ("total_searches", 0),
    ("files_found", 0),
    ("demo_mode", False),
]:
    if k not in st.session_state:
        st.session_state[k] = v

# ── Sidebar ───────────────────────────────────────────────────
sidebar_cfg = render_sidebar(DEFAULT_BACKEND)
BACKEND_URL = sidebar_cfg["backend_url"]
MAX_RESULTS = sidebar_cfg["max_results"]
SORT_ORDER = sidebar_cfg["sort_order"]
quick_query = sidebar_cfg["quick_query"]


# ── API helpers ───────────────────────────────────────────────
def call_chat(message: str) -> dict:
    try:
        with httpx.Client(timeout=150) as client:
            resp = client.post(f"{BACKEND_URL}/chat", json={
                "message": message,
                "session_id": st.session_state.session_id,
            })
            resp.raise_for_status()
            return resp.json()
    except httpx.ConnectError:
        return {"message": f"⚠️ Backend offline at `{BACKEND_URL}`. Run `start.bat` first.", "files": [], "tool_called": False}
    except httpx.HTTPStatusError as e:
        return {"message": f"❌ Backend error {e.response.status_code}: {e.response.text[:200]}", "files": [], "tool_called": False}
    except Exception as e:
        return {"message": f"❌ Error: {e}", "files": [], "tool_called": False}


def process_message(user_input: str) -> None:
    if not user_input.strip():
        return
    st.session_state.messages.append({"role": "user", "content": user_input})
    st.session_state.total_searches += 1

    with st.spinner("🔍 TailorTalk AI is searching your Drive…"):
        result = call_chat(user_input)

    ai_text = result.get("message", "I couldn't process that.")
    files = result.get("files", [])
    demo = result.get("demo_mode", False)
    query_used = result.get("query_used")

    # Append query info to the message if a search was made
    display_text = ai_text
    if query_used and result.get("tool_called"):
        display_text += f"\n\n<sub>🔧 Query: `{query_used}`</sub>"

    st.session_state.messages.append({"role": "assistant", "content": display_text})
    st.session_state.demo_mode = demo

    if files:
        st.session_state.search_results = files
        st.session_state.files_found += len(files)
    elif result.get("tool_called"):
        st.session_state.search_results = []


# Handle quick query from sidebar
if quick_query:
    process_message(quick_query)
    st.rerun()

# ── GSAP Header ───────────────────────────────────────────────
components.html(GSAP_HTML, height=230, scrolling=False)

# ── Demo mode warning ─────────────────────────────────────────
if st.session_state.demo_mode:
    st.markdown("""
    <div style="background:rgba(255,165,0,.1);border:1px solid rgba(255,165,0,.3);
      border-radius:10px;padding:.6rem 1rem;font-size:.78rem;color:rgba(255,200,100,.9);
      margin-bottom:.75rem;text-align:center;">
      🟡 <b>Demo Mode</b> — Showing sample files. Upload a Service Account JSON in the sidebar to search your real Drive.
    </div>
    """, unsafe_allow_html=True)

# ── Stats row ─────────────────────────────────────────────────
searches = st.session_state.total_searches
found = st.session_state.files_found
msgs = len(st.session_state.messages)

st.markdown(f"""
<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:.75rem;
  margin:.3rem 0 1.2rem;max-width:600px;margin-inline:auto;">
  <div class="stat-card">
    <div class="stat-num" style="color:#c9a84c;">{searches}</div>
    <div class="stat-label">Searches</div>
  </div>
  <div class="stat-card">
    <div class="stat-num" style="color:#f0d080;">{found}</div>
    <div class="stat-label">Files Found</div>
  </div>
  <div class="stat-card">
    <div class="stat-num" style="color:#06d6f0;">{msgs}</div>
    <div class="stat-label">Messages</div>
  </div>
</div>
""", unsafe_allow_html=True)

# ── Main layout ───────────────────────────────────────────────
left_col, right_col = st.columns([3, 2], gap="large")

# ── LEFT: Chat ────────────────────────────────────────────────
with left_col:
    st.markdown("""
    <div style="font-family:'Bebas Neue',sans-serif;font-size:1.05rem;letter-spacing:3px;
      color:rgba(201,168,76,.7);margin-bottom:.6rem;text-transform:uppercase;">
      💬 Conversation
    </div>
    """, unsafe_allow_html=True)

    chat_box = st.container(height=460, border=False)
    with chat_box:
        for msg in st.session_state.messages:
            avatar = "🚀" if msg["role"] == "assistant" else "👤"
            with st.chat_message(msg["role"], avatar=avatar):
                st.markdown(msg["content"], unsafe_allow_html=True)

    if prompt := st.chat_input("Ask me to find any file… e.g. 'Find Q4 financial report PDF'"):
        process_message(prompt)
        st.rerun()

    st.markdown("""
    <div style="padding:.3rem 0;color:rgba(248,248,255,.25);font-size:.72rem;letter-spacing:1px;">
      <span class="typing-dot"></span><span class="typing-dot"></span><span class="typing-dot"></span>
      &nbsp;TailorTalk AI · LangGraph ReAct Agent · Google Drive API v3
    </div>
    """, unsafe_allow_html=True)

# ── RIGHT: Results ────────────────────────────────────────────
with right_col:
    st.markdown("""
    <div class="results-header">📂 Results</div>
    <div style="font-size:.7rem;letter-spacing:2px;color:rgba(248,248,255,.25);
      text-transform:uppercase;margin-bottom:.8rem;">
      Files from your Google Drive
    </div>
    """, unsafe_allow_html=True)

    if st.session_state.search_results:
        render_file_grid(st.session_state.search_results)

        # Advanced direct search
        with st.expander("🔧 Advanced: Direct Drive Query", expanded=False):
            st.markdown("""
            <div style="font-size:.72rem;color:rgba(248,248,255,.4);margin-bottom:.5rem;">
              Build a raw <code>q</code> parameter query for the Drive API:
            </div>
            """, unsafe_allow_html=True)
            raw_q = st.text_input(
                "Drive API Query",
                placeholder="name contains 'report' and mimeType='application/pdf'",
                key="raw_query", label_visibility="collapsed"
            )
            c1, c2 = st.columns(2)
            with c1:
                incl_sub = st.checkbox("Include subfolders", value=True, key="incl_sub")
            with c2:
                if st.button("⚡ Execute", use_container_width=True) and raw_q:
                    try:
                        with httpx.Client(timeout=30) as client:
                            r = client.post(f"{BACKEND_URL}/search", json={
                                "query": raw_q,
                                "page_size": MAX_RESULTS,
                                "order_by": SORT_ORDER,
                                "include_subfolders": incl_sub,
                            })
                            r.raise_for_status()
                            data = r.json()
                            st.session_state.search_results = data.get("files", [])
                            if data.get("demo_mode"):
                                st.info("ℹ️ Demo mode — upload credentials for live search")
                            st.rerun()
                    except Exception as e:
                        st.error(f"Search failed: {e}")
    else:
        # Empty state
        st.markdown("""
        <div style="text-align:center;padding:2.5rem 1rem;
          background:rgba(201,168,76,.03);border:1px dashed rgba(201,168,76,.15);
          border-radius:20px;animation:pulse 3s ease-in-out infinite;">
          <div style="font-size:2.5rem;margin-bottom:.6rem;">🔍</div>
          <div style="font-family:'Bebas Neue',sans-serif;font-size:1.3rem;
            letter-spacing:3px;color:rgba(201,168,76,.6);">No Results Yet</div>
          <div style="font-size:.72rem;color:rgba(248,248,255,.2);margin-top:.4rem;letter-spacing:1px;">
            Ask a question to discover files
          </div>
        </div>
        <style>@keyframes pulse{0%,100%{box-shadow:0 0 0 rgba(201,168,76,0);}50%{box-shadow:0 0 25px rgba(201,168,76,.07);}}</style>
        """, unsafe_allow_html=True)

        st.markdown("<div style='height:.6rem'></div>", unsafe_allow_html=True)
        st.markdown("""
        <div style="font-family:'Bebas Neue',sans-serif;font-size:.95rem;
          letter-spacing:3px;color:rgba(201,168,76,.5);margin-bottom:.6rem;">
          💡 Try These
        </div>
        """, unsafe_allow_html=True)

        samples = [
            "Find the latest financial report",
            "Show me all PDF invoices",
            "Search spreadsheets with sales data",
            "Find presentations modified this month",
            "Show images from last week",
            "Find files containing 'marketing'",
        ]
        for q in samples:
            if st.button(f"→ {q}", key=f"s_{q[:20]}", use_container_width=True):
                process_message(q)
                st.rerun()
