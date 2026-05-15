# 🚀 TailorTalk AI — Google Drive File Discovery Assistant

> **Conversational AI agent** that searches, filters, and discovers files within Google Drive using natural language — powered by **LangGraph + FastAPI + Streamlit + Gemini**.

---

## ✨ Features

| Feature | Details |
|---|---|
| 💬 Conversational Chat | Natural language queries with full conversation memory |
| 🔍 Smart Drive Search | Translates intent → Google Drive API `q` queries |
| 🛠️ Tool Calling | LangGraph agent calls `DriveSearchTool` automatically |
| 📊 File Cards | Rich cards with icon, type, date, owner, preview & download |
| ⚡ Quick Searches | One-click sidebar chips for common searches |
| 🌙 Dark Glassmorphism UI | Premium animated Streamlit interface |
| 🔄 Multi-turn Memory | Remembers context across the conversation session |
| 🏃 Demo Mode | Works without credentials using realistic sample data |

---

## 🏗️ Architecture

```
User ↔ Streamlit Frontend
         ↓ HTTP POST /chat
       FastAPI Backend
         ↓ LangGraph Agent (ReAct)
       LLM (Gemini / Groq / OpenAI)
         ↓ Tool call: drive_search
       DriveSearchTool
         ↓ files.list API
       Google Drive
```

---

## 🚀 Quick Start (Local)

### 1. Prerequisites
- Python 3.11+
- Google Cloud project with Drive API enabled
- Service Account with access to the Drive folder

### 2. Clone & Setup

```bash
git clone <your-repo-url>
cd TailorTalk_AI

# Copy environment file
cp .env.example .env
# Edit .env with your API keys
```

### 3. Configure Environment

Edit `.env`:
```env
GEMINI_API_KEY=your_gemini_api_key
LLM_PROVIDER=gemini
LLM_MODEL=gemini-1.5-flash
GOOGLE_SERVICE_ACCOUNT_FILE=credentials/service_account.json
GOOGLE_DRIVE_FOLDER_ID=1qkx58doSeYrcLjHPDysJyVJ36PsSqqlt
```

### 4. Google Drive Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a project → Enable **Google Drive API**
3. Create a **Service Account** → Download `service_account.json`
4. Place it at `credentials/service_account.json`
5. Copy the [sample Drive folder](https://drive.google.com/drive/folders/1qkx58doSeYrcLjHPDysJyVJ36PsSqqlt) to your Drive
6. **Share** the folder with the service account email (from the JSON file)

### 5. Install & Run Backend

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Backend runs at: http://localhost:8000  
API Docs: http://localhost:8000/docs

### 6. Run Frontend (new terminal)

```bash
cd frontend
pip install -r requirements.txt
streamlit run app.py
```

Frontend runs at: http://localhost:8501

---

## 🐳 Docker Deployment

```bash
# Copy and configure .env
cp .env.example .env
# Edit .env with your credentials

# Start all services
docker-compose up --build
```

- Frontend: http://localhost:8501
- Backend: http://localhost:8000

---

## ☁️ Cloud Deployment

### Backend → Railway / Render / Fly.io

```bash
# Railway
railway login
railway init
railway up

# Render: connect GitHub repo, set environment variables
# Fly.io
fly launch
fly deploy
```

Set environment variables on the platform:
- `GEMINI_API_KEY`
- `GOOGLE_DRIVE_FOLDER_ID`
- `GOOGLE_SERVICE_ACCOUNT_JSON` (paste the JSON contents)

### Frontend → Streamlit Cloud

1. Push to GitHub
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Connect repo → set `frontend/app.py` as main file
4. Add secrets: `BACKEND_URL=https://your-backend.railway.app`

---

## 🔍 Example Queries

| Natural Language | Generated Drive Query |
|---|---|
| "Find financial reports" | `name contains 'financial'` |
| "Show PDF invoices from April" | `name contains 'invoice' and mimeType='application/pdf' and modifiedTime > '2025-04-01T00:00:00'` |
| "Sales spreadsheets" | `name contains 'sales' and mimeType='application/vnd.google-apps.spreadsheet'` |
| "Files modified last week" | `modifiedTime > '2025-05-08T00:00:00'` |
| "Marketing strategy documents" | `fullText contains 'marketing strategy'` |
| "All images" | `mimeType = 'image/jpeg' or mimeType = 'image/png'` |

---

## 📁 Project Structure

```
TailorTalk_AI/
├── backend/
│   ├── main.py              # FastAPI app + endpoints
│   ├── agents/
│   │   └── tailortalk_agent.py  # LangGraph ReAct agent
│   ├── tools/
│   │   └── drive_search_tool.py # LangChain DriveSearchTool
│   ├── services/
│   │   └── drive_service.py     # Google Drive API wrapper
│   ├── prompts/
│   │   └── system_prompt.py     # Expert system prompt
│   ├── utils/
│   │   ├── config.py            # Pydantic settings
│   │   └── logger.py            # Structured logging
│   └── requirements.txt
├── frontend/
│   ├── app.py               # Main Streamlit app
│   ├── components/
│   │   ├── file_card.py     # Animated file cards
│   │   └── sidebar.py       # Sidebar UI component
│   ├── styles/
│   │   └── theme.css        # Glassmorphism dark theme
│   └── requirements.txt
├── credentials/             # Service account JSON (not committed)
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

---

## 🔑 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/chat` | Conversational AI chat |
| `POST` | `/search` | Direct Drive query |
| `GET` | `/health` | Health check |
| `GET` | `/history/{session_id}` | Chat history |
| `DELETE` | `/session/{session_id}` | Clear session |

---

## 🎯 LLM Provider Support

| Provider | Model Example |
|---|---|
| Gemini | `gemini-1.5-flash`, `gemini-1.5-pro` |
| Groq | `llama3-8b-8192`, `mixtral-8x7b-32768` |
| OpenAI | `gpt-4o-mini`, `gpt-4o` |

---

## 📄 License

MIT License — built for the TailorTalk AI assignment.
