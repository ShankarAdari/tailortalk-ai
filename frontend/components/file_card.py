"""
TailorTalk AI – File Card Component (Kinetic Typography Edition)
Gold-accented animated cards with GSAP-style entrance via CSS.
"""
from __future__ import annotations
import streamlit as st

MIME_ICONS = {
    "application/pdf": ("📄", "#ef4444", "PDF"),
    "application/vnd.google-apps.document":    ("📝", "#3b82f6", "Doc"),
    "application/vnd.google-apps.spreadsheet": ("📊", "#22c55e", "Sheet"),
    "application/vnd.google-apps.presentation":("📽️", "#f59e0b", "Slides"),
    "application/vnd.google-apps.folder":      ("📁", "#c9a84c", "Folder"),
    "image/jpeg": ("🖼️", "#ec4899", "JPEG"),
    "image/png":  ("🖼️", "#a855f7", "PNG"),
    "video/mp4":  ("🎬", "#06b6d4", "Video"),
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ("📄","#3b82f6","DOCX"),
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet":       ("📊","#22c55e","XLSX"),
}


def _fmt_size(b) -> str:
    try:
        b = int(b)
        if b < 1024:           return f"{b} B"
        if b < 1024**2:        return f"{b/1024:.1f} KB"
        if b < 1024**3:        return f"{b/1024**2:.1f} MB"
        return                        f"{b/1024**3:.1f} GB"
    except Exception:
        return "—"


def _fmt_date(d: str) -> str:
    if not d: return "—"
    try:
        from datetime import datetime, timezone
        dt = datetime.fromisoformat(d.replace("Z", "+00:00"))
        now = datetime.now(timezone.utc)
        delta = now - dt
        if delta.days == 0:    return "Today"
        if delta.days == 1:    return "Yesterday"
        if delta.days < 7:     return f"{delta.days}d ago"
        if delta.days < 30:    return f"{delta.days//7}w ago"
        return dt.strftime("%b %d, %Y")
    except Exception:
        return d[:10] if len(d) >= 10 else d


def _card_html(file: dict, index: int = 0) -> str:
    """Return HTML string for a single file card."""
    mime     = file.get("mimeType", "")
    icon, color, ftype = MIME_ICONS.get(mime, ("📎", "#c9a84c", "File"))
    name     = file.get("name", "Untitled").replace("<", "&lt;").replace(">", "&gt;")
    modified = _fmt_date(file.get("modifiedTime", ""))
    size     = _fmt_size(file.get("size", 0)) if file.get("size") else "—"
    owner    = (file.get("owners") or [{}])[0].get("displayName", "Unknown")
    link     = file.get("webViewLink", "#")
    delay    = index * 0.07

    return f"""
    <div style="
      position:relative;
      background:rgba(15,10,30,0.7);
      border:1px solid rgba(201,168,76,0.15);
      border-radius:14px;padding:1rem;
      margin-bottom:.75rem;
      cursor:pointer;
      animation:slideIn .4s ease {delay}s both;
      transition:border-color .2s,box-shadow .2s;
    " onclick="window.open('{link}','_blank')"
      onmouseover="this.style.borderColor='rgba(201,168,76,0.4)';this.style.boxShadow='0 0 20px rgba(201,168,76,0.1)'"
      onmouseout="this.style.borderColor='rgba(201,168,76,0.15)';this.style.boxShadow='none'">
      <div style="position:absolute;top:0;left:0;right:0;height:2px;
        background:linear-gradient(90deg,transparent,{color},transparent);opacity:.7;border-radius:14px 14px 0 0;"></div>

      <div style="display:flex;align-items:flex-start;gap:.75rem;">
        <div style="width:44px;height:44px;border-radius:10px;flex-shrink:0;
          background:{color}18;border:1px solid {color}30;
          display:flex;align-items:center;justify-content:center;font-size:1.3rem;">{icon}</div>

        <div style="flex:1;min-width:0;">
          <div style="font-weight:700;font-size:.88rem;color:#f8f8ff;
            white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin-bottom:.2rem;"
            title="{name}">{name}</div>
          <div style="display:flex;gap:.4rem;align-items:center;">
            <span style="background:{color}20;border:1px solid {color}30;
              color:{color};font-size:.6rem;letter-spacing:1.5px;
              text-transform:uppercase;padding:.15rem .5rem;border-radius:100px;">{ftype}</span>
            <span style="font-size:.65rem;color:rgba(248,248,255,.3);">{modified}</span>
          </div>
        </div>

        <a href="{link}" target="_blank" style="
          background:rgba(201,168,76,.12);border:1px solid rgba(201,168,76,.25);
          color:#c9a84c;text-decoration:none;
          font-size:.62rem;letter-spacing:2px;text-transform:uppercase;
          padding:.3rem .65rem;border-radius:6px;white-space:nowrap;flex-shrink:0;"
          onclick="event.stopPropagation()">Open ↗</a>
      </div>

      <div style="display:flex;gap:1.5rem;margin-top:.65rem;
        padding-top:.55rem;border-top:1px solid rgba(255,255,255,.05);
        font-size:.66rem;color:rgba(248,248,255,.3);letter-spacing:.5px;">
        <span>👤 {owner}</span><span>📦 {size}</span>
      </div>
    </div>"""


def render_file_grid(files: list[dict]) -> None:
    """Render all file cards as a single HTML block via st.components to avoid markdown sandboxing."""
    import streamlit.components.v1 as components

    count = len(files)
    label = "file" if count == 1 else "files"

    cards_html = "".join(_card_html(f, i) for i, f in enumerate(files))

    html = f"""<!DOCTYPE html><html><head>
    <link href="https://fonts.googleapis.com/css2?family=Bebas+Neue&family=Inter:wght@400;700&display=swap" rel="stylesheet">
    <style>
      * {{ margin:0;padding:0;box-sizing:border-box; }}
      body {{ background:transparent;font-family:'Inter',sans-serif;padding:4px; }}
      @keyframes slideIn {{
        from {{ opacity:0;transform:translateY(14px); }}
        to   {{ opacity:1;transform:translateY(0); }}
      }}
      .header {{
        font-family:'Bebas Neue',sans-serif;font-size:.85rem;letter-spacing:3px;
        color:rgba(201,168,76,.6);margin-bottom:.75rem;text-transform:uppercase;
      }}
    </style></head><body>
    <div class="header">✦ {count} {label} discovered</div>
    {cards_html}
    </body></html>"""

    height = min(80 + count * 110, 560)
    components.html(html, height=height, scrolling=True)
