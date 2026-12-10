"""Post-call summaries use the saved, redacted transcript and recorded tool facts."""
import asyncio
import json
import logging
from datetime import datetime, timezone

from pydantic import BaseModel, Field
from sqlalchemy import select
from database import SessionLocal
from gemini import get_gemini_service
from insights import CallInsights, SummaryJob
from models import CallTranscript

logger = logging.getLogger(__name__)


class Summary(BaseModel):
    purpose: str = Field(max_length=350)
    main_questions: list[str] = Field(max_length=6)
    outcome: str = Field(max_length=350)
    unresolved: list[str] = Field(max_length=6)
    languages: list[str] = Field(max_length=4)
    evidence_ids: list[str] = Field(min_length=1, max_length=12)


def take_job():
    with SessionLocal.begin() as db:
        job = db.scalar(select(SummaryJob).where(SummaryJob.state=="pending")
                        .order_by(SummaryJob.created_at).limit(1).with_for_update())
        if job is None:
            return None
        rows = db.scalars(select(CallTranscript).where(CallTranscript.call_id==job.call_id)
                          .order_by(CallTranscript.id).limit(120)).all()
        turns = [{"id":r.transcript_id,"speaker":r.speaker,"text":r.transcript_text[:900]} for r in rows]
        if len(turns)<2 or not any(t["speaker"]=="CALLER" for t in turns):
            job.state="insufficient_transcript"
            return None
        insight=db.get(CallInsights,job.call_id)
        job.state="processing"
        return job.call_id, turns, (insight.report if insight else {})


def finish(call_id, state, summary=None):
    with SessionLocal.begin() as db:
        job=db.get(SummaryJob,call_id)
        if job and job.state=="processing":
            job.state=state
            job.summary=summary


async def process_one(generate):
    work=await asyncio.to_thread(take_job)
    if work is None:
        return False
    call_id,turns,facts=work
    try:
        async with asyncio.timeout(25):
            result=await generate(json.dumps({"transcript":turns,"lookups":facts},ensure_ascii=False),Summary)
        if not set(result.evidence_ids).issubset(t["id"] for t in turns):
            raise ValueError("Unrecognized evidence")
        await asyncio.to_thread(finish,call_id,"complete",result.model_dump())
    except Exception:
        await asyncio.to_thread(finish,call_id,"failed")
        logger.warning("Post-call summary failed; transcript retained.")
    return True


async def summary_worker():
    # Single-worker deployment. A previously interrupted request is never re-billed automatically.
    def recover():
        with SessionLocal.begin() as db:
            db.query(SummaryJob).filter_by(state="processing").update({"state":"interrupted"})
    await asyncio.to_thread(recover)
    while True:
        try:
            done=await process_one(get_gemini_service().generate_summary)
        except Exception:
            logger.warning("Summary store unavailable.")
            done=False
        await asyncio.sleep(1 if done else 10)
