"""Call session persistence, transcript tracking, and analytics queries.

All SQLite/SQLAlchemy operations for call history and dashboard analytics live
here so WebSocket handlers and FastAPI routes stay decoupled and clean.
"""

import math
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from insights import CallInsights, SummaryJob
from models import CallSession, CallTranscript

VALID_CALL_STATUSES = {"COMPLETED", "FAILED", "DISCONNECTED", "IN_PROGRESS"}


def _utc_now() -> datetime:
    """Return a timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


def mask_phone_number(raw_number: str | None) -> str:
    """Mask all but the last 4 characters of a caller phone number."""
    if not raw_number:
        return "Unknown"
    cleaned = raw_number.strip()
    if not cleaned:
        return "Unknown"
    if len(cleaned) <= 4:
        return "*" * len(cleaned)
    if cleaned.startswith("+") and len(cleaned) > 7:
        prefix = cleaned[:3]
        tail = cleaned[-4:]
        return f"{prefix}{'*' * (len(cleaned) - 7)}{tail}"
    return f"{'*' * (len(cleaned) - 4)}{cleaned[-4:]}"


def _serialize_call(call: CallSession) -> dict[str, Any]:
    """Serialize a CallSession ORM row into a JSON-ready dict."""
    return {
        "call_id": call.call_id,
        "stream_sid": call.stream_sid,
        "masked_caller_number": call.masked_caller_number,
        "started_at": call.started_at,
        "ended_at": call.ended_at,
        "duration_seconds": call.duration_seconds,
        "status": call.status,
        "disconnect_reason": call.disconnect_reason,
        "total_messages": call.total_messages,
    }


def _serialize_transcript(entry: CallTranscript) -> dict[str, Any]:
    """Serialize a CallTranscript ORM row into a JSON-ready dict."""
    return {
        "transcript_id": entry.transcript_id,
        "call_id": entry.call_id,
        "speaker": entry.speaker,
        "transcript_text": entry.transcript_text,
        "timestamp": entry.timestamp,
    }


def start_call_session(
    db: Session,
    call_id: str,
    stream_sid: str | None = None,
    caller_number: str | None = None,
) -> str:
    """Create a CallSession row if it does not already exist (idempotent)."""
    existing = db.scalar(select(CallSession).where(CallSession.call_id == call_id))
    if existing is not None:
        if stream_sid and not existing.stream_sid:
            existing.stream_sid = stream_sid
            db.commit()
        return existing.call_id

    session = CallSession(
        call_id=call_id,
        stream_sid=stream_sid,
        masked_caller_number=mask_phone_number(caller_number),
        started_at=_utc_now(),
        status="IN_PROGRESS",
        duration_seconds=0,
        total_messages=0,
    )
    db.add(session)
    db.commit()
    return call_id


def append_transcript_message(
    db: Session,
    call_id: str,
    speaker: str,
    text: str,
) -> bool:
    """Persist a complete caller or LibraVoice utterance, avoiding duplicates."""
    cleaned = " ".join(text.split()).strip()
    if not cleaned:
        return False

    normalized_speaker = speaker.strip().upper()
    if normalized_speaker not in {"CALLER", "LIBRAVOICE"}:
        normalized_speaker = "LIBRAVOICE"

    call = db.scalar(select(CallSession).where(CallSession.call_id == call_id))
    if call is None:
        return False

    last_entry = db.scalar(
        select(CallTranscript)
        .where(CallTranscript.call_id == call_id)
        .order_by(CallTranscript.id.desc())
        .limit(1)
    )
    if (
        last_entry is not None
        and last_entry.speaker == normalized_speaker
        and last_entry.transcript_text == cleaned
    ):
        return False

    entry = CallTranscript(
        transcript_id=f"TR-{uuid.uuid4().hex[:12]}",
        call_id=call_id,
        speaker=normalized_speaker,
        transcript_text=cleaned,
        timestamp=_utc_now(),
    )
    db.add(entry)
    call.total_messages += 1
    db.commit()
    return True


def finalize_call_session(
    db: Session,
    call_id: str,
    status: str,
    disconnect_reason: str | None = None,
) -> None:
    """Finalize a CallSession with end timestamp, duration, and outcome status."""
    call = db.scalar(select(CallSession).where(CallSession.call_id == call_id))
    if call is None:
        return

    final_status = status.strip().upper()
    if final_status not in VALID_CALL_STATUSES:
        final_status = "DISCONNECTED"

    now = _utc_now()
    started = call.started_at
    if started.tzinfo is None:
        started = started.replace(tzinfo=timezone.utc)

    call.ended_at = now
    call.duration_seconds = max(0, int((now - started).total_seconds()))
    call.status = final_status
    if disconnect_reason:
        call.disconnect_reason = disconnect_reason[:250]
    db.commit()


def list_calls_in_db(
    db: Session,
    page: int = 1,
    page_size: int = 10,
    status: str | None = None,
    search: str | None = None,
) -> dict[str, Any]:
    """Return paginated call sessions ordered newest first."""
    stmt = select(CallSession)
    count_stmt = select(func.count(CallSession.id))

    if status and status.strip().upper() != "ALL":
        norm_status = status.strip().upper()
        stmt = stmt.where(CallSession.status == norm_status)
        count_stmt = count_stmt.where(CallSession.status == norm_status)

    if search and search.strip():
        like_term = f"%{search.strip()}%"
        cond = or_(
            CallSession.call_id.ilike(like_term),
            CallSession.masked_caller_number.ilike(like_term),
            CallSession.disconnect_reason.ilike(like_term),
        )
        stmt = stmt.where(cond)
        count_stmt = count_stmt.where(cond)

    total = int(db.scalar(count_stmt) or 0)
    total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
    offset = (page - 1) * page_size

    rows = list(
        db.scalars(
            stmt.order_by(CallSession.started_at.desc(), CallSession.id.desc())
            .offset(offset)
            .limit(page_size)
        ).all()
    )

    return {
        "items": [_serialize_call(row) for row in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }


def get_call_detail_in_db(db: Session, call_id: str) -> dict[str, Any] | None:
    """Return a single CallSession by call_id."""
    call = db.scalar(select(CallSession).where(CallSession.call_id == call_id))
    if call is None:
        return None
    return _serialize_call(call)


def get_call_transcript_in_db(db: Session, call_id: str) -> dict[str, Any] | None:
    """Return call details and chronological transcript entries."""
    call = db.scalar(select(CallSession).where(CallSession.call_id == call_id))
    if call is None:
        return None

    entries = list(
        db.scalars(
            select(CallTranscript)
            .where(CallTranscript.call_id == call_id)
            .order_by(CallTranscript.timestamp.asc(), CallTranscript.id.asc())
        ).all()
    )
    job = db.get(SummaryJob, call_id)
    insight = db.get(CallInsights, call_id)
    return {
        "generated_summary": {"state":job.state,"content":job.summary} if job else None,
        "insights": insight.report if insight else None,
        "call": _serialize_call(call),
        "transcripts": [_serialize_transcript(entry) for entry in entries],
    }


def get_analytics_overview_in_db(db: Session) -> dict[str, Any]:
    """Compute overview KPI metrics across all recorded calls."""
    calls = list(db.scalars(select(CallSession)).all())
    total_calls = len(calls)
    successful_calls = sum(1 for c in calls if c.status == "COMPLETED")
    failed_calls = sum(1 for c in calls if c.status == "FAILED")
    disconnected_calls = sum(1 for c in calls if c.status == "DISCONNECTED")
    active_calls = sum(1 for c in calls if c.status == "IN_PROGRESS")

    finished = [c for c in calls if c.status != "IN_PROGRESS"]
    total_seconds = sum(c.duration_seconds for c in finished)
    avg_duration = round(total_seconds / len(finished), 1) if finished else 0.0
    total_minutes = round(total_seconds / 60.0, 2)

    return {
        "total_calls": total_calls,
        "successful_calls": successful_calls,
        "failed_calls": failed_calls,
        "disconnected_calls": disconnected_calls,
        "active_calls": active_calls,
        "average_duration_seconds": avg_duration,
        "total_conversation_minutes": total_minutes,
    }


def get_analytics_calls_by_date_in_db(db: Session, days: int = 7) -> dict[str, Any]:
    """Return daily call counts for the last `days` UTC days."""
    today = _utc_now().date()
    start_date = today - timedelta(days=days - 1)

    buckets: dict[str, dict[str, int]] = {}
    for offset in range(days):
        day_str = (start_date + timedelta(days=offset)).isoformat()
        buckets[day_str] = {
            "total": 0,
            "completed": 0,
            "failed": 0,
            "disconnected": 0,
        }

    calls = list(db.scalars(select(CallSession)).all())
    for call in calls:
        day_str = call.started_at.date().isoformat()
        if day_str not in buckets:
            continue
        buckets[day_str]["total"] += 1
        if call.status == "COMPLETED":
            buckets[day_str]["completed"] += 1
        elif call.status == "FAILED":
            buckets[day_str]["failed"] += 1
        elif call.status == "DISCONNECTED":
            buckets[day_str]["disconnected"] += 1

    series = [
        {"date": day_str, **counts}
        for day_str, counts in buckets.items()
    ]
    return {"days": days, "series": series}


def get_analytics_status_in_db(db: Session) -> dict[str, Any]:
    """Return call counts grouped by outcome status."""
    calls = list(db.scalars(select(CallSession)).all())
    counts = {
        "COMPLETED": 0,
        "FAILED": 0,
        "DISCONNECTED": 0,
        "IN_PROGRESS": 0,
    }
    for call in calls:
        counts[call.status] = counts.get(call.status, 0) + 1

    return {
        "total_calls": len(calls),
        "distribution": [
            {"status": status_key, "count": count}
            for status_key, count in counts.items()
        ],
    }


def get_analytics_usage_in_db(db: Session) -> dict[str, Any]:
    """Return duration and message volume statistics."""
    calls = list(
        db.scalars(
            select(CallSession).order_by(CallSession.started_at.desc(), CallSession.id.desc())
        ).all()
    )
    if not calls:
        return {
            "min_duration_seconds": 0,
            "max_duration_seconds": 0,
            "avg_duration_seconds": 0.0,
            "total_messages": 0,
            "avg_messages_per_call": 0.0,
            "recent_durations": [],
        }

    finished = [c for c in calls if c.status != "IN_PROGRESS"]
    durations = [c.duration_seconds for c in finished]
    total_messages = sum(c.total_messages for c in calls)

    recent_points = [
        {
            "call_id": c.call_id,
            "started_at": c.started_at,
            "duration_seconds": c.duration_seconds,
            "status": c.status,
            "total_messages": c.total_messages,
        }
        for c in reversed(calls[:15])
    ]

    return {
        "min_duration_seconds": min(durations) if durations else 0,
        "max_duration_seconds": max(durations) if durations else 0,
        "avg_duration_seconds": round(sum(durations) / len(durations), 1) if durations else 0.0,
        "total_messages": total_messages,
        "avg_messages_per_call": round(total_messages / len(calls), 1),
        "recent_durations": recent_points,
    }
