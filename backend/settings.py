"""Production startup checks and transcript retention."""
import asyncio
import os
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit
from sqlalchemy import delete, select
from database import DATABASE_URL, SessionLocal
from limits import positive_setting
from insights import CallInsights, IssueReview, SummaryJob
from models import CallTranscript


def validate_config(origins):
    for key, default in (("MAX_CALL_SECONDS",600),("MAX_CONCURRENT_CALLS",4),("CHAT_REQUESTS_PER_MINUTE",20),("TRANSCRIPT_RETENTION_DAYS",30)):
        positive_setting(key,default)
    if os.getenv("APP_ENV") != "production":
        return
    for key in ("GEMINI_API_KEY","ADMIN_PASSWORD_HASH","EXOTEL_WS_USER","EXOTEL_WS_PASSWORD","CORS_ORIGINS"):
        if not os.getenv(key,"").strip():
            raise RuntimeError(f"Missing production setting: {key}")
    if not DATABASE_URL.startswith("postgresql+psycopg://"):
        raise RuntimeError("DATABASE_URL must specify persistent PostgreSQL using psycopg.")
    if any(urlsplit(origin).scheme != "https" or not urlsplit(origin).hostname or "*" in origin for origin in origins):
        raise RuntimeError("CORS_ORIGINS requires exact HTTPS frontend origins.")


def purge_expired():
    cutoff=datetime.now(timezone.utc)-timedelta(days=positive_setting("TRANSCRIPT_RETENTION_DAYS",30))
    with SessionLocal.begin() as db:
        db.execute(delete(SummaryJob).where(SummaryJob.created_at<cutoff))
        db.execute(delete(IssueReview).where(IssueReview.call_id.in_(select(CallInsights.call_id).where(CallInsights.created_at<cutoff))))
        db.execute(delete(CallInsights).where(CallInsights.created_at<cutoff))
        db.execute(delete(CallTranscript).where(CallTranscript.timestamp<cutoff))


async def retention_loop():
    while True:
        await asyncio.to_thread(purge_expired)
        await asyncio.sleep(3600)
