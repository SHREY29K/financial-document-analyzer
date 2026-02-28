"""
database.py — BONUS FEATURE: Database Integration
Stores analysis results and user data using SQLite (via SQLAlchemy).
For production, swap sqlite:///./financial_analyzer.db with a PostgreSQL URL.
"""

import os
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import SQLAlchemyError

# ─── Database Setup ────────────────────────────────────────────────────────────
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./financial_analyzer.db")

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# ─── Models ────────────────────────────────────────────────────────────────────

class AnalysisResult(Base):
    """Stores the results of each financial document analysis."""
    __tablename__ = "analysis_results"

    id            = Column(Integer, primary_key=True, index=True)
    job_id        = Column(String(36), unique=True, index=True, nullable=False)  # UUID
    filename      = Column(String(255), nullable=False)
    query         = Column(Text, nullable=False)
    status        = Column(String(20), default="pending")   # pending | processing | completed | failed
    result        = Column(Text, nullable=True)              # Full analysis text
    error_message = Column(Text, nullable=True)             # Error details if failed
    created_at    = Column(DateTime, default=datetime.utcnow)
    completed_at  = Column(DateTime, nullable=True)
    duration_secs = Column(Float, nullable=True)            # How long the analysis took


class UserRequest(Base):
    """Tracks every API request for usage monitoring."""
    __tablename__ = "user_requests"

    id          = Column(Integer, primary_key=True, index=True)
    job_id      = Column(String(36), index=True, nullable=False)
    endpoint    = Column(String(100), nullable=False)
    ip_address  = Column(String(45), nullable=True)
    user_agent  = Column(String(255), nullable=True)
    requested_at = Column(DateTime, default=datetime.utcnow)


# ─── Init ──────────────────────────────────────────────────────────────────────

def init_db():
    """Create all tables. Call once on startup."""
    Base.metadata.create_all(bind=engine)


def get_db():
    """FastAPI dependency — yields a DB session and closes it after use."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ─── CRUD Helpers ──────────────────────────────────────────────────────────────

def create_analysis_record(db: Session, job_id: str, filename: str, query: str) -> AnalysisResult:
    """Insert a new analysis record with status='pending'."""
    record = AnalysisResult(
        job_id=job_id,
        filename=filename,
        query=query,
        status="pending"
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def update_analysis_result(
    db: Session,
    job_id: str,
    status: str,
    result: str = None,
    error_message: str = None,
    duration_secs: float = None
) -> AnalysisResult:
    """Update an existing analysis record with result or error."""
    record = db.query(AnalysisResult).filter(AnalysisResult.job_id == job_id).first()
    if record:
        record.status        = status
        record.result        = result
        record.error_message = error_message
        record.completed_at  = datetime.utcnow()
        record.duration_secs = duration_secs
        db.commit()
        db.refresh(record)
    return record


def get_analysis_by_job_id(db: Session, job_id: str) -> AnalysisResult:
    """Fetch an analysis record by job_id."""
    return db.query(AnalysisResult).filter(AnalysisResult.job_id == job_id).first()


def get_recent_analyses(db: Session, limit: int = 20):
    """Fetch the most recent analysis records."""
    return (
        db.query(AnalysisResult)
        .order_by(AnalysisResult.created_at.desc())
        .limit(limit)
        .all()
    )


def log_user_request(db: Session, job_id: str, endpoint: str, ip: str = None, user_agent: str = None):
    """Log an incoming API request."""
    req = UserRequest(
        job_id=job_id,
        endpoint=endpoint,
        ip_address=ip,
        user_agent=user_agent
    )
    db.add(req)
    db.commit()
