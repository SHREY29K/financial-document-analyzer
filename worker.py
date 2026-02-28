"""
worker.py — BONUS FEATURE: Queue Worker Model
Uses Celery + Redis to handle concurrent analysis requests asynchronously.

HOW IT WORKS:
1. FastAPI receives an upload → saves file → pushes a Celery task to Redis queue → returns job_id immediately
2. This Celery worker picks up the task from the queue, runs the CrewAI analysis, saves result to DB
3. Client polls GET /status/{job_id} to check progress and retrieve result when done

SETUP:
    # Start Redis (Docker):
    docker run -d -p 6379:6379 redis:alpine

    # Start the Celery worker (in a separate terminal):
    celery -A worker worker --loglevel=info --concurrency=4

    # Then start FastAPI as usual:
    python main.py
"""

import os
import time
from datetime import datetime
from celery import Celery
from dotenv import load_dotenv

load_dotenv()

# ─── Celery App ────────────────────────────────────────────────────────────────
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery(
    "financial_analyzer",
    broker=REDIS_URL,
    backend=REDIS_URL,
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,           # Only ack after task completes (safe retry on crash)
    worker_prefetch_multiplier=1,  # One task at a time per worker process
    result_expires=86400,          # Keep results in Redis for 24 hours
)


# ─── Celery Task ───────────────────────────────────────────────────────────────

@celery_app.task(bind=True, max_retries=2, default_retry_delay=10, name="analyze_document")
def analyze_document_task(self, job_id: str, query: str, file_path: str):
    """
    Celery task that runs the CrewAI financial analysis pipeline.
    Imported here (not at module level) to avoid circular imports.

    Args:
        job_id:    UUID identifying this analysis job
        query:     User's analysis query
        file_path: Path to the saved PDF file on disk
    """
    from sqlalchemy.orm import Session
    from database import SessionLocal, update_analysis_result

    db: Session = SessionLocal()
    start_time = time.time()

    try:
        # Update DB: mark as processing
        update_analysis_result(db, job_id, status="processing")

        # Import here to avoid loading all of CrewAI at worker startup
        from crewai import Crew, Process
        from agents import financial_analyst
        from task import financial_analysis_task

        financial_crew = Crew(
            agents=[financial_analyst],
            tasks=[financial_analysis_task],
            process=Process.sequential,
        )

        result = financial_crew.kickoff({'query': query, 'file_path': file_path})
        duration = round(time.time() - start_time, 2)

        # Save completed result to DB
        update_analysis_result(
            db,
            job_id=job_id,
            status="completed",
            result=str(result),
            duration_secs=duration
        )

        # Clean up the uploaded file after processing
        if os.path.exists(file_path):
            os.remove(file_path)

        return {"status": "completed", "job_id": job_id, "duration_secs": duration}

    except Exception as exc:
        duration = round(time.time() - start_time, 2)
        error_msg = str(exc)

        # Save error to DB
        update_analysis_result(
            db,
            job_id=job_id,
            status="failed",
            error_message=error_msg,
            duration_secs=duration
        )

        # Retry up to max_retries times
        try:
            raise self.retry(exc=exc)
        except self.MaxRetriesExceededError:
            return {"status": "failed", "job_id": job_id, "error": error_msg}

    finally:
        db.close()
