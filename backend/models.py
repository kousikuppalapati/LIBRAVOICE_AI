"""Database ORM models and Pydantic API schemas for LibraVoice."""

from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator
from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


def _utc_now() -> datetime:
    """Return a timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------------------
# SQLAlchemy ORM Models (SQLite now, PostgreSQL-compatible later)
# ---------------------------------------------------------------------------


class Book(Base):
    """Represents a unique book title in the college library catalog."""

    __tablename__ = "books"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    author: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    isbn: Mapped[str | None] = mapped_column(String(32), unique=True, index=True, nullable=True)
    branch: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    category: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    publisher: Mapped[str | None] = mapped_column(String(180), nullable=True)
    publication_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, nullable=False
    )

    copies: Mapped[list["BookCopy"]] = relationship(
        back_populates="book",
        cascade="all, delete-orphan",
    )


class BookCopy(Base):
    """Represents an individual physical copy of a book with shelf location."""

    __tablename__ = "book_copies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    book_id: Mapped[int] = mapped_column(
        ForeignKey("books.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    accession_number: Mapped[str] = mapped_column(
        String(64), unique=True, index=True, nullable=False
    )
    availability_status: Mapped[str] = mapped_column(
        String(32), default="AVAILABLE", index=True, nullable=False
    )
    shelf_number: Mapped[str] = mapped_column(String(32), nullable=False)
    rack_number: Mapped[str] = mapped_column(String(32), nullable=False)
    floor: Mapped[str] = mapped_column(String(64), nullable=False)
    department: Mapped[str] = mapped_column(String(120), nullable=False)

    book: Mapped[Book] = relationship(back_populates="copies")


class LibraryInformation(Base):
    """Represents general library rules, hours, holidays, and contact details."""

    __tablename__ = "library_information"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    information_type: Mapped[str] = mapped_column(
        String(80), unique=True, index=True, nullable=False
    )
    information_value: Mapped[str] = mapped_column(Text, nullable=False)


class CallSession(Base):
    """Represents a student phone call session with the AI librarian."""

    __tablename__ = "call_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    call_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    stream_sid: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    masked_caller_number: Mapped[str] = mapped_column(
        String(64), default="Unknown", index=True, nullable=False
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, index=True, nullable=False
    )
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default="IN_PROGRESS", index=True, nullable=False
    )
    disconnect_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    total_messages: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    transcripts: Mapped[list["CallTranscript"]] = relationship(
        back_populates="call_session",
        cascade="all, delete-orphan",
        order_by="CallTranscript.timestamp",
    )


class CallTranscript(Base):
    """Represents a single utterance in a live or historical call transcript."""

    __tablename__ = "call_transcripts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    transcript_id: Mapped[str] = mapped_column(
        String(64), unique=True, index=True, nullable=False
    )
    call_id: Mapped[str] = mapped_column(
        ForeignKey("call_sessions.call_id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    speaker: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    transcript_text: Mapped[str] = mapped_column(Text, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, index=True, nullable=False
    )

    call_session: Mapped[CallSession] = relationship(back_populates="transcripts")


class DemoReservation(Base):
    """Demo book reservation linked to a demo student and library book/copy."""

    __tablename__ = "demo_reservations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    reservation_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    student_id: Mapped[str] = mapped_column(String(64), default="student", index=True, nullable=False)
    book_id: Mapped[int] = mapped_column(
        ForeignKey("books.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    copy_id: Mapped[int | None] = mapped_column(
        ForeignKey("book_copies.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    status: Mapped[str] = mapped_column(String(32), default="PENDING", index=True, nullable=False)
    requested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, index=True, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, nullable=False
    )
    cancellation_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)


# ---------------------------------------------------------------------------
# Pydantic Schemas
# ---------------------------------------------------------------------------


class DatabaseStatus(BaseModel):
    """Database connectivity metadata returned in health checks."""

    connected: bool
    dialect: str


class GeminiStatus(BaseModel):
    """Gemini configuration readiness without exposing credentials."""

    configured: bool
    model: str


class HealthResponse(BaseModel):
    """Response payload for GET /health."""

    status: Literal["ok", "degraded"]
    service: str
    environment: str
    timestamp: datetime
    database: DatabaseStatus
    gemini: GeminiStatus


class WebSocketEvent(BaseModel):
    """Structured message envelope for future live transcript WebSocket events."""

    type: str = Field(..., description="Event type, e.g. connected, pong, transcript, status")
    message: str | None = None
    event_id: str = Field(default_factory=lambda: uuid4().hex)
    call_id: str | None = None
    utterance_id: str | None = None
    elapsed_ms: int | None = None
    sequence: int = 0
    speaker: str | None = None
    timestamp: datetime = Field(default_factory=_utc_now)


class ChatRequest(BaseModel):
    """Request payload for POST /api/chat."""

    message: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="Student or user message for the AI librarian.",
    )
    history: list[dict[str, str]] | None = Field(
        default=None,
        description="Optional prior conversation turns for continuous chat context.",
    )

    @field_validator("message")
    @classmethod
    def validate_non_empty_message(cls, value: str) -> str:
        """Trim surrounding whitespace and reject blank messages."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Message cannot be blank or whitespace only.")
        return cleaned


class ChatResponse(BaseModel):
    """Response payload returned by POST /api/chat."""

    response: str
    model: str
    timestamp: datetime = Field(default_factory=_utc_now)


class BookSummary(BaseModel):
    """Book catalog item with aggregated copy counts and primary shelf location."""

    id: int
    title: str
    author: str
    isbn: str | None = None
    branch: str
    category: str
    publisher: str | None = None
    publication_year: int | None = None
    description: str | None = None
    total_copies: int
    available_copies: int
    issued_copies: int
    reserved_copies: int
    shelf_location: str


class CopyLocationItem(BaseModel):
    """Physical location details for an individual copy."""

    copy_id: int
    accession_number: str
    availability_status: str
    shelf_number: str
    rack_number: str
    floor: str
    department: str


class BookDetailResponse(BookSummary):
    """Detailed book view including individual copy records."""

    copies: list[CopyLocationItem]


class BookAvailabilityResponse(BaseModel):
    """Copy availability breakdown for a single book."""

    book_id: int
    title: str
    branch: str
    total_copies: int
    available_copies: int
    issued_copies: int
    reserved_copies: int


class BookLocationResponse(BaseModel):
    """Physical shelf and rack locations for available copies of a book."""

    book_id: int
    title: str
    branch: str
    available_count: int
    available_locations: list[CopyLocationItem]
    message: str


class LibraryInfoItem(BaseModel):
    """Single library information entry."""

    id: int
    information_type: str
    information_value: str


class BranchSummary(BaseModel):
    """Branch-wise book and copy distribution."""

    branch: str
    branch_name: str
    book_count: int
    total_copies: int
    available_copies: int
    issued_copies: int
    reserved_copies: int


class CallSessionSummary(BaseModel):
    """Summary of a tracked phone call session."""

    call_id: str
    stream_sid: str | None = None
    masked_caller_number: str
    started_at: datetime
    ended_at: datetime | None = None
    duration_seconds: int
    status: str
    disconnect_reason: str | None = None
    total_messages: int


class CallListResponse(BaseModel):
    """Paginated response for GET /api/calls."""

    items: list[CallSessionSummary]
    total: int
    page: int
    page_size: int
    total_pages: int


class CallTranscriptItem(BaseModel):
    """Single transcript entry returned by GET /api/calls/{call_id}/transcript."""

    transcript_id: str
    call_id: str
    speaker: str
    transcript_text: str
    timestamp: datetime


class CallTranscriptResponse(BaseModel):
    """Full call details and chronological transcript."""

    call: CallSessionSummary
    generated_summary: dict | None = None
    insights: dict | None = None
    transcripts: list[CallTranscriptItem]


class AnalyticsOverviewResponse(BaseModel):
    """High-level KPI metrics for GET /api/analytics/overview."""

    total_calls: int
    successful_calls: int
    failed_calls: int
    disconnected_calls: int
    active_calls: int
    average_duration_seconds: float
    total_conversation_minutes: float


class DailyCallCount(BaseModel):
    """Call volume breakdown for a single date."""

    date: str
    total: int
    completed: int
    failed: int
    disconnected: int


class AnalyticsCallsByDateResponse(BaseModel):
    """Response for GET /api/analytics/calls."""

    days: int
    series: list[DailyCallCount]


class StatusDistributionItem(BaseModel):
    """Single status count for GET /api/analytics/status."""

    status: str
    count: int


class AnalyticsStatusResponse(BaseModel):
    """Call outcome distribution for GET /api/analytics/status."""

    total_calls: int
    distribution: list[StatusDistributionItem]


class DurationTrendPoint(BaseModel):
    """Recent call duration point for trend visualization."""

    call_id: str
    started_at: datetime
    duration_seconds: int
    status: str
    total_messages: int


class AnalyticsUsageResponse(BaseModel):
    """Duration and conversation statistics for GET /api/analytics/usage."""

    min_duration_seconds: int
    max_duration_seconds: int
    avg_duration_seconds: float
    total_messages: int
    avg_messages_per_call: float
    recent_durations: list[DurationTrendPoint]


class ReservationCreateRequest(BaseModel):
    book_id: int = Field(..., ge=1)


class ReservationCancelRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=250)


class ReservationDecisionRequest(BaseModel):
    approve: bool
    copy_id: int | None = None
    reason: str | None = Field(default=None, max_length=250)


class ReservationResponse(BaseModel):
    reservation_id: str
    student_id: str
    book_id: int
    book_title: str
    book_author: str
    book_branch: str
    copy_id: int | None = None
    accession_number: str | None = None
    shelf_location: str | None = None
    status: str
    requested_at: datetime
    updated_at: datetime
    cancellation_reason: str | None = None
