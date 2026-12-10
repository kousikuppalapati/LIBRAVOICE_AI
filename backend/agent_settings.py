"""Per-call preferences. The server always appends its own disclosure and grounding rules."""
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy import JSON
from sqlalchemy.orm import Mapped, mapped_column
from database import Base, SessionLocal


class AgentPreferences(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    generate_summaries: bool = False
    greeting: str = Field(default="Welcome to LibraVoice. How can I help you find a library book?", min_length=5, max_length=200)
    response_style: Literal["Concise", "Detailed on request"] = "Concise"
    silence_seconds: int = Field(default=12, ge=8, le=90)
    farewell_seconds: int = Field(default=24, ge=10, le=120)


class AgentConfiguration(Base):
    __tablename__ = "agent_configuration"
    id: Mapped[int] = mapped_column(primary_key=True)
    preferences: Mapped[dict] = mapped_column(JSON)


def read_preferences(db):
    row = db.get(AgentConfiguration, 1)
    return AgentPreferences.model_validate(row.preferences) if row else AgentPreferences()


def session_preferences():
    with SessionLocal() as db:
        return read_preferences(db)
