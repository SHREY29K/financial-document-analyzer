# 📊 Financial Document Analyzer

An AI-powered financial document analysis system built with **FastAPI** + **CrewAI** multi-agent pipeline. Upload any financial PDF (e.g. Tesla Q2 2025 report) and receive structured, fact-based analysis from specialized AI agents.

---

## 🐛 Bugs Found & Fixed

The original codebase contained **19 bugs** across 5 files. Here is a complete record:

### `tools.py` — 5 bugs

| # | Bug | Type | Fix |
|---|-----|------|-----|
| 1 | `from crewai_tools import tools` — `tools` is not a valid export | ImportError | Changed to `from langchain_community.document_loaders import PyPDFLoader` |
| 2 | `Pdf(file_path=path).load()` — `Pdf` class never imported | NameError | Replaced with `PyPDFLoader(file_path=path).load()` |
| 3 | `async def read_data_tool(...)` — CrewAI tools must be synchronous | Runtime Error | Removed `async` keyword |
| 4 | `read_data_tool` called on class without `@staticmethod` | TypeError | Added `@staticmethod` decorator |
| 5 | Same `async` + missing `@staticmethod` issue in `InvestmentTool` and `RiskTool` | Runtime Error | Applied same fixes |

### `agents.py` — 4 bugs

| # | Bug | Type | Fix |
|---|-----|------|-----|
| 6 | `from crewai.agents import Agent` — wrong import path | ImportError | Changed to `from crewai import Agent, LLM` |
| 7 | `llm = llm` — NameError, llm was never defined | NameError | Replaced with `llm = LLM(model="gemini/gemini-1.5-flash", api_key=...)` |
| 8 | `tool=[...]` (singular) — invalid Agent parameter | Logical Error | Changed to `tools=[...]` (plural) |
| 9 | All agent goals/backstories instructed hallucination and fake financial advice | Design/Safety Bug | Completely rewrote all 4 agents with professional, compliant goals |

### `task.py` — 4 bugs

| # | Bug | Type | Fix |
|---|-----|------|-----|
| 10 | Task named `analyze_financial_document` collides with FastAPI route of same name in `main.py` | Fatal Name Collision | Renamed to `financial_analysis_task` |
| 11 | All task descriptions told agents to fabricate URLs, make up data, and contradict themselves | Design/Safety Bug | Rewrote all task descriptions to be accurate and document-grounded |
| 12 | `verification` task assigned `agent=financial_analyst` instead of `agent=verifier` | Logical Error | Fixed to use `agent=verifier` |
| 13 | `investment_analysis` and `risk_assessment` tasks both used `financial_analyst`; specialized agents never used | Design Bug | Assigned `investment_advisor` and `risk_assessor` to their correct tasks |

### `main.py` — 4 bugs

| # | Bug | Type | Fix |
|---|-----|------|-----|
| 14 | `from task import analyze_financial_document` then defining route `async def analyze_financial_document(...)` — imported Task object silently overwritten | Fatal Runtime Error | Updated import to `financial_analysis_task` |
| 15 | `file_path` passed to `run_crew()` but never forwarded to `crew.kickoff()` | Logical Error | Added `'file_path': file_path` to kickoff inputs |
| 16 | `run_crew()` is synchronous but called directly inside `async` FastAPI handler | Blocking Event Loop | Wrapped in `await loop.run_in_executor(None, ...)` |
| 17 | `uvicorn.run(..., reload=True)` in production entry point | Architecture Issue | Changed to `reload=False` |

### `README.md` — 1 bug

| # | Bug | Type | Fix |
|---|-----|------|-----|
| 18 | `pip install -r requirement.txt` — filename wrong (missing 's') | Typo | Fixed to `requirements.txt` |

---

## ✨ Bonus Features Implemented

### 1. 🔁 Queue Worker Model (Celery + Redis)
- `worker.py` — Celery task that runs the CrewAI pipeline asynchronously
- `POST /analyze` returns a `job_id` immediately (HTTP 202) when Redis is available
- `GET /status/{job_id}` lets clients poll for results
- Automatic retry on failure (up to 2 retries)
- Falls back to synchronous mode automatically if Redis is not running

### 2. 🗄️ Database Integration (SQLAlchemy + SQLite/PostgreSQL)
- `database.py` — SQLAlchemy models and CRUD helpers
- `AnalysisResult` table stores every analysis job (status, result, duration, timestamps)
- `UserRequest` table logs every API call (IP, user agent, endpoint)
- `GET /history` endpoint to browse past analyses
- `DELETE /history/{job_id}` to remove specific records
- SQLite by default; swap `DATABASE_URL` env var for PostgreSQL in production

---

## 🚀 Setup & Usage

### Prerequisites
- Python 3.10+
- Google API key (Gemini) from [Google AI Studio](https://aistudio.google.com/)
- *(Optional for async mode)* Docker for Redis

### 1. Clone & Install

```bash
git clone https://github.com/YOUR_USERNAME/financial-document-analyzer.git
cd financial-document-analyzer
pip install -r requirements.txt
```

### 2. Environment Variables

Create a `.env` file in the project root:

```env
GOOGLE_API_KEY=your_google_api_key_here
SERPER_API_KEY=your_serper_api_key_here        # optional, for web search tool
DATABASE_URL=sqlite:///./financial_analyzer.db  # or postgresql://user:pass@host/db
REDIS_URL=redis://localhost:6379/0              # optional, for async queue
```

### 3. Add Sample Document

```bash
mkdir -p data
# Download Tesla Q2 2025 report:
curl -o data/sample.pdf https://www.tesla.com/sites/default/files/downloads/TSLA-Q2-2025-Update.pdf
```

### 4. Run the Server

**Synchronous mode (no Redis needed):**
```bash
python main.py
```

**Async mode with queue (requires Redis):**
```bash
# Terminal 1 — Start Redis
docker run -d -p 6379:6379 redis:alpine

# Terminal 2 — Start Celery worker
celery -A worker worker --loglevel=info --concurrency=4

# Terminal 3 — Start API
python main.py
```

---

## 📡 API Documentation

### `GET /`
Health check. Returns API status and available endpoints.

**Response:**
```json
{
  "message": "Financial Document Analyzer API is running",
  "version": "2.0.0",
  "queue_enabled": true
}
```

---

### `POST /analyze`
Upload a financial PDF for analysis.

**Request:** `multipart/form-data`

| Field | Type     | Required | Description |
|-------|----------|----------|-------------|
| `file`  | PDF file | ✅ Yes   | The financial document to analyze |
| `query` | string   | ❌ No    | Your analysis question (default: general analysis) |

**Synchronous Response (no Redis):**
```json
{
  "status": "completed",
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "query": "What was the revenue in Q2 2025?",
  "analysis": "Tesla Q2 2025 total revenue was $22.5B...",
  "file_processed": "TSLA-Q2-2025-Update.pdf",
  "duration_secs": 12.4
}
```

**Async Response (with Redis, HTTP 202):**
```json
{
  "status": "queued",
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "message": "Analysis queued. Poll /status/{job_id} for results.",
  "poll_url": "/status/550e8400-e29b-41d4-a716-446655440000"
}
```

**curl example:**
```bash
curl -X POST "http://localhost:8000/analyze" \
  -F "file=@data/sample.pdf" \
  -F "query=Summarize the key financial highlights for Q2 2025"
```

---

### `GET /status/{job_id}`
*(Bonus)* Poll the status of an async analysis job.

**Response:**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "completed",
  "filename": "TSLA-Q2-2025-Update.pdf",
  "query": "Summarize the key financial highlights",
  "analysis": "Tesla Q2 2025 highlights include...",
  "created_at": "2025-02-27T10:00:00",
  "completed_at": "2025-02-27T10:00:14",
  "duration_secs": 14.2
}
```

Possible `status` values: `pending` → `processing` → `completed` / `failed`

---

### `GET /history`
*(Bonus)* View recent analysis jobs.

**Query params:** `?limit=20` (max 100)

```bash
curl "http://localhost:8000/history?limit=10"
```

---

### `DELETE /history/{job_id}`
*(Bonus)* Delete a specific analysis record.

```bash
curl -X DELETE "http://localhost:8000/history/550e8400-e29b-41d4-a716-446655440000"
```

---

## 🏗️ Project Architecture

```
financial-document-analyzer/
│
├── main.py           # FastAPI app — routes, startup, orchestration
├── agents.py         # CrewAI agent definitions (4 agents)
├── task.py           # CrewAI task definitions (4 tasks)
├── tools.py          # Custom PDF reader tool + search tool
│
├── database.py       # BONUS: SQLAlchemy models + CRUD helpers
├── worker.py         # BONUS: Celery task for async queue processing
│
├── requirements.txt  # All dependencies
├── .env.example      # Template for environment variables
├── data/             # Uploaded PDFs stored here temporarily
└── README.md         # This file
```

### Agent Roles

| Agent | Role | Assigned Tasks |
|-------|------|----------------|
| `financial_analyst` | Senior Financial Analyst | `financial_analysis_task` |
| `verifier` | Document Verifier | `verification` |
| `investment_advisor` | Investment Advisor | `investment_analysis` |
| `risk_assessor` | Risk Assessment Analyst | `risk_assessment` |

---

## ⚠️ Disclaimer

All analysis output is for **informational purposes only** and does not constitute financial advice. Always consult a qualified financial advisor before making investment decisions.
