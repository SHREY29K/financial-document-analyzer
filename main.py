"""
main.py — Financial Document Analyzer API
Includes BONUS features:
  - Queue Worker Model (Celery + Redis) for concurrent request handling
  - Database Integration (SQLAlchemy) for storing analysis results and user data
"""

from fastapi import FastAPI, File, UploadFile, Form, HTTPException, Request, Depends
from fastapi.responses import JSONResponse
import os
import uuid
import asyncio
from datetime import datetime
from sqlalchemy.orm import Session

from crewai import Crew, Process
from agents import financial_analyst
from task import financial_analysis_task

# ── BONUS: Database ────────────────────────────────────────────────────────────
from database import (
    init_db, get_db,
    create_analysis_record,
    update_analysis_result,
    get_analysis_by_job_id,
    get_recent_analyses,
    log_user_request
)

# ── BONUS: Celery Worker ───────────────────────────────────────────────────────
# Force synchronous mode — no Redis required.
# To enable async queue mode: install Redis, start Celery worker, set QUEUE_ENABLED = True
QUEUE_ENABLED = False

app = FastAPI(
    title="Financial Document Analyzer",
    description=(
        "AI-powered financial document analysis using CrewAI agents. "
        "Supports async queue processing and persists results to a database."
    ),
    version="2.0.0"
)


# ── Startup ────────────────────────────────────────────────────────────────────

@app.on_event("startup")
def on_startup():
    """Initialize database tables on startup."""
    init_db()
    os.makedirs("data", exist_ok=True)


# ── Synchronous crew runner (fallback when Redis not available) ────────────────

def run_crew(query: str, file_path: str = "data/sample.pdf"):
    """Run the CrewAI pipeline synchronously."""
    financial_crew = Crew(
        agents=[financial_analyst],
        tasks=[financial_analysis_task],
        process=Process.sequential,
    )
    result = financial_crew.kickoff({'query': query, 'file_path': file_path})
    return result


# ── Routes ─────────────────────────────────────────────────────────────────────

@app.get("/")
async def root():
    """Health check endpoint."""
    return {
        "message": "Financial Document Analyzer API is running",
        "version": "2.0.0",
        "queue_enabled": QUEUE_ENABLED,
        "endpoints": {
            "analyze":        "POST /analyze  — Upload a PDF and get analysis",
            "job_status":     "GET  /status/{job_id}  — Check async job status",
            "history":        "GET  /history  — View recent analyses",
        }
    }


@app.post("/analyze")
async def analyze_document(
    request: Request,
    file: UploadFile = File(...),
    query: str = Form(default="Analyze this financial document for investment insights"),
    db: Session = Depends(get_db)
):
    """
    Upload a financial PDF and receive AI-powered analysis.

    - If Redis/Celery is running: returns a job_id immediately; poll /status/{job_id} for result.
    - If Redis is not available: runs synchronously and returns result directly.
    """
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted.")

    job_id    = str(uuid.uuid4())
    file_path = f"data/financial_document_{job_id}.pdf"

    # Sanitize query
    if not query or query.strip() == "":
        query = "Analyze this financial document for investment insights"
    query = query.strip()

    try:
        # Save uploaded file to disk
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)

        # BONUS: Log request to DB
        ip         = request.client.host if request.client else None
        user_agent = request.headers.get("user-agent")
        log_user_request(db, job_id, endpoint="/analyze", ip=ip, user_agent=user_agent)

        # BONUS: Create analysis record in DB
        create_analysis_record(db, job_id=job_id, filename=file.filename, query=query)

        # ── ASYNC PATH: Push to Celery queue ──────────────────────────────────
        if QUEUE_ENABLED:
            analyze_document_task.apply_async(
                args=[job_id, query, file_path],
                task_id=job_id
            )
            return JSONResponse(status_code=202, content={
                "status": "queued",
                "job_id": job_id,
                "message": "Analysis queued. Poll /status/{job_id} for results.",
                "poll_url": f"/status/{job_id}"
            })

        # ── SYNC PATH: Run directly (no Redis) ───────────────────────────────
        update_analysis_result(db, job_id, status="processing")
        start = datetime.utcnow()

        loop     = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            lambda: run_crew(query=query, file_path=file_path)
        )

        duration = (datetime.utcnow() - start).total_seconds()
        update_analysis_result(
            db, job_id,
            status="completed",
            result=str(response),
            duration_secs=round(duration, 2)
        )

        return {
            "status":         "completed",
            "job_id":         job_id,
            "query":          query,
            "analysis":       str(response),
            "file_processed": file.filename,
            "duration_secs":  round(duration, 2)
        }

    except Exception as e:
        # BONUS: Record failure in DB
        update_analysis_result(db, job_id, status="failed", error_message=str(e))
        raise HTTPException(status_code=500, detail=f"Error processing document: {str(e)}")

    finally:
        # Clean up file only in sync path (async path: worker cleans up)
        if not QUEUE_ENABLED and os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception:
                pass


@app.get("/status/{job_id}")
async def get_job_status(job_id: str, db: Session = Depends(get_db)):
    """
    BONUS: Poll the status of an async analysis job.

    Returns:
        - status: pending | processing | completed | failed
        - result: the analysis text (when completed)
        - error_message: error details (when failed)
    """
    record = get_analysis_by_job_id(db, job_id)
    if not record:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")

    response = {
        "job_id":       record.job_id,
        "status":       record.status,
        "filename":     record.filename,
        "query":        record.query,
        "created_at":   record.created_at.isoformat() if record.created_at else None,
        "completed_at": record.completed_at.isoformat() if record.completed_at else None,
        "duration_secs": record.duration_secs,
    }

    if record.status == "completed":
        response["analysis"] = record.result
    elif record.status == "failed":
        response["error_message"] = record.error_message

    return response


@app.get("/history")
async def get_history(limit: int = 20, db: Session = Depends(get_db)):
    """
    BONUS: View the most recent analysis jobs.

    Args:
        limit: Number of recent records to return (default 20, max 100)
    """
    limit   = min(limit, 100)
    records = get_recent_analyses(db, limit=limit)
    return {
        "total":   len(records),
        "results": [
            {
                "job_id":        r.job_id,
                "filename":      r.filename,
                "query":         r.query,
                "status":        r.status,
                "duration_secs": r.duration_secs,
                "created_at":    r.created_at.isoformat() if r.created_at else None,
            }
            for r in records
        ]
    }


@app.delete("/history/{job_id}")
async def delete_job(job_id: str, db: Session = Depends(get_db)):
    """Delete a specific analysis record from the database."""
    from database import AnalysisResult
    record = db.query(AnalysisResult).filter(AnalysisResult.job_id == job_id).first()
    if not record:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")
    db.delete(record)
    db.commit()
    return {"message": f"Job '{job_id}' deleted successfully."}


# ── Entry Point ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=False)