"""Extract auditable call observations from structured tool outputs."""
from datetime import datetime, timezone
from sqlalchemy import JSON, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column
from database import Base, SessionLocal


class CallInsights(Base):
    __tablename__ = "call_insights"
    call_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    report: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


def tool_observation(name, result, elapsed):
    book = result.get("book") or result
    observation = {"tool":name, "elapsed_ms":elapsed}
    for key in ("title","branch","available_copies","available_count","count"):
        if key in book:
            observation[key] = book[key]
    if "error" in result:
        observation["issue"] = "Lookup failed"
    elif result.get("found") is False or result.get("count") == 0:
        observation["issue"] = "No matching library record"
    elif book.get("available_copies",book.get("available_count")) == 0:
        observation["issue"] = "All copies unavailable"
    return observation


def save_report(call_id, outcome, observations, first_audio_ms):
    titles = list(dict.fromkeys(o["title"] for o in observations if o.get("title")))
    report = {"outcome":outcome, "titles":titles, "tools":observations,"first_audio_ms":first_audio_ms,
              "issues":list(dict.fromkeys(o["issue"] for o in observations if "issue" in o))}
    with SessionLocal.begin() as db:
        db.merge(CallInsights(call_id=call_id,report=report))
        from agent_settings import read_preferences
        if read_preferences(db).generate_summaries and db.get(SummaryJob,call_id) is None:
            db.add(SummaryJob(call_id=call_id))

class SummaryJob(Base):
    __tablename__ = "call_summary_jobs"
    call_id: Mapped[str] = mapped_column(String(128),primary_key=True)
    state: Mapped[str] = mapped_column(String(32),default="pending",index=True)
    summary: Mapped[dict | None] = mapped_column(JSON,nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc))


class IssueReview(Base):
    __tablename__ = "issue_reviews"
    call_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    note: Mapped[str] = mapped_column(String(500))
    resolved: Mapped[bool] = mapped_column(default=False)
