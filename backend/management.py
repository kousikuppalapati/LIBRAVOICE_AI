"""Authenticated catalogue maintenance; writes and audit entries commit together."""
from typing import Literal
from collections import Counter
from math import ceil
from statistics import median
from insights import CallInsights, IssueReview
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy import String, Text, DateTime, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, Mapped, mapped_column
from agent_settings import AgentPreferences, AgentConfiguration, read_preferences
from auth import require_admin
from database import Base, get_db
from models import Book, BookCopy, LibraryInformation
from seed import BRANCH_METADATA
from library_service import get_book_details_in_db

router = APIRouter(prefix="/api/admin", dependencies=[Depends(require_admin)])


class AuditEntry(Base):
    __tablename__ = "admin_audit"
    id: Mapped[int] = mapped_column(primary_key=True)
    action: Mapped[str] = mapped_column(String(80))
    resource: Mapped[str] = mapped_column(Text)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class Form(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class BookFields(Form):
    title: str = Field(min_length=1, max_length=255)
    author: str = Field(min_length=1, max_length=255)
    branch: str = Field(min_length=1, max_length=32)
    category: str = Field(min_length=1, max_length=120)


class CopyFields(Form):
    accession_number: str = Field(min_length=1, max_length=64)
    availability_status: Literal["AVAILABLE","ISSUED","RESERVED"]
    floor: str = Field(min_length=1,max_length=64)
    shelf_number: str = Field(min_length=1,max_length=32)
    rack_number: str = Field(min_length=1,max_length=32)
    department: str = Field(min_length=1,max_length=120)


class KnowledgeFields(Form):
    information_value: str = Field(min_length=1,max_length=4000)


def commit(db, action, resource):
    db.add(AuditEntry(action=action,resource=str(resource)))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Record conflicts with existing library data.") from None


def require_record(db, model, record_id):
    record=db.get(model,record_id)
    if record is None:
        raise HTTPException(404,"Record not found.")
    return record


def update_fields(record, payload):
    for field,value in payload.model_dump().items():
        setattr(record,field,value)


def validate_branch(payload):
    if payload.branch not in BRANCH_METADATA:
        raise HTTPException(422, "Select a configured academic branch.")


@router.post("/books",status_code=201)
def add_book(payload:BookFields,db:Session=Depends(get_db)):
    validate_branch(payload)
    book=Book(**payload.model_dump())
    db.add(book)
    db.flush()
    commit(db,"book.created",book.id)
    return get_book_details_in_db(db,book.id)


@router.put("/books/{book_id}")
def edit_book(book_id:int,payload:BookFields,db:Session=Depends(get_db)):
    validate_branch(payload)
    update_fields(require_record(db,Book,book_id),payload)
    commit(db,"book.updated",book_id)
    return get_book_details_in_db(db,book_id)


@router.delete("/books/{book_id}")
def delete_book(book_id:int,db:Session=Depends(get_db)):
    book=require_record(db,Book,book_id)
    if book.copies:
        raise HTTPException(409,"A title with physical copies must remain in the catalogue.")
    db.delete(book)
    commit(db,"book.deleted",book_id)
    return {"deleted":True}


@router.post("/books/{book_id}/copies",status_code=201)
def add_copy(book_id:int,payload:CopyFields,db:Session=Depends(get_db)):
    require_record(db,Book,book_id)
    db.add(BookCopy(book_id=book_id,**payload.model_dump()))
    commit(db,"copy.created",payload.accession_number)
    return get_book_details_in_db(db,book_id)


@router.put("/copies/{copy_id}")
def edit_copy(copy_id:int,payload:CopyFields,db:Session=Depends(get_db)):
    copy=require_record(db,BookCopy,copy_id)
    update_fields(copy,payload)
    commit(db,"copy.updated",copy_id)
    return get_book_details_in_db(db,copy.book_id)


@router.put("/knowledge/{info_id}")
def edit_knowledge(info_id:int,payload:KnowledgeFields,db:Session=Depends(get_db)):
    row=require_record(db,LibraryInformation,info_id)
    row.information_value=payload.information_value
    commit(db,"knowledge.updated",info_id)
    return {"id":row.id,"information_type":row.information_type,"information_value":row.information_value}

@router.get("/agent")
def agent_preferences(db:Session=Depends(get_db)):
    return read_preferences(db)


@router.put("/agent")
def configure_agent(payload:AgentPreferences, db:Session=Depends(get_db)):
    db.merge(AgentConfiguration(id=1, preferences=payload.model_dump()))
    commit(db, "agent.updated", 1)
    return payload

class ReviewFields(Form):
    resolved: bool
    note: str = Field(max_length=500,default="")


@router.put("/insights/{call_id}/review")
def review_issue(call_id:str, payload:ReviewFields, db:Session=Depends(get_db)):
    insight=require_record(db,CallInsights,call_id)
    if not insight.report.get("issues"):
        raise HTTPException(409,"No recorded lookup issue for this call.")
    db.merge(IssueReview(call_id=call_id,**payload.model_dump()))
    commit(db,"issue.reviewed",call_id)
    return payload


@router.get("/insights")
def operational_insights(days:int=Query(default=30,ge=1,le=90),db:Session=Depends(get_db)):
    cutoff=datetime.now(timezone.utc)-timedelta(days=days)
    rows=db.execute(select(CallInsights,IssueReview).outerjoin(IssueReview,IssueReview.call_id==CallInsights.call_id)
                    .where(CallInsights.created_at>=cutoff).order_by(CallInsights.created_at.desc())).all()
    tools=[]
    titles=Counter()
    unresolved=[]
    transport=[]
    for row,review in rows:
        report=row.report
        if report.get("first_audio_ms") is not None:
            transport.append(report["first_audio_ms"])
        titles.update(report.get("titles",[]))
        tools.extend(t["elapsed_ms"] for t in report.get("tools",[]) if "elapsed_ms" in t)
        if report.get("issues"):
            unresolved.append({"call_id":row.call_id,"issues":report["issues"],"resolved":review.resolved if review else False,
                               "note":review.note if review else ""})
    def timing(values):
        values.sort()
        return {"count":len(values),"median":median(values) if values else None,
                "p95":values[ceil(.95*len(values))-1] if len(values)>=20 else None}
    return {"calls":len(rows),"audio":timing(transport),"tools":timing(tools),
            "titles":titles.most_common(10),"issues":unresolved}

class CatalogueImport(Form):
    content: str = Field(min_length=1,max_length=200_000)
    apply: bool = False


@router.post("/catalogue-import")
def import_catalogue(payload:CatalogueImport,db:Session=Depends(get_db)):
    """Validate the entire upload before any write, preserving existing records on retry."""
    import csv
    from io import StringIO
    from pydantic import ValidationError
    fields=["title","author","branch","category"]
    reader=csv.DictReader(StringIO(payload.content.lstrip("\ufeff")),strict=True)
    if reader.fieldnames!=fields:
        raise HTTPException(422,"Use CSV headers title,author,branch,category in that order.")
    existing={(title.casefold(),author.casefold(),branch) for title,author,branch in db.execute(select(Book.title,Book.author,Book.branch))}
    records=[]
    skipped=0
    try:
        for line,row in enumerate(reader,2):
            if line>501:
                raise HTTPException(422,"Import at most 500 rows at a time.")
            try:
                book=BookFields.model_validate(row)
                validate_branch(book)
            except (ValidationError,HTTPException):
                raise HTTPException(422,f"Invalid catalogue fields or branch on row {line}.") from None
            key=(book.title.casefold(),book.author.casefold(),book.branch)
            if key in existing:
                skipped+=1
                continue
            existing.add(key)
            records.append(book)
    except csv.Error:
        raise HTTPException(422,"Malformed CSV quoting.") from None
    if payload.apply and records:
        db.add_all([Book(**record.model_dump()) for record in records])
        commit(db,"catalogue.imported",len(records))
    return {"rows":records,"skipped":skipped,"applied":payload.apply}


@router.get("/audit")
def recent_audit(db:Session=Depends(get_db)):
    rows=db.scalars(select(AuditEntry).order_by(AuditEntry.id.desc()).limit(100)).all()
    return [{"id":row.id,"action":row.action,"resource":row.resource,"timestamp":row.timestamp} for row in rows]


@router.get("/diagnostics")
def diagnostics(db:Session=Depends(get_db)):
    import os
    from database import check_database_health
    from gemini import get_gemini_service
    from limits import active
    healthy,dialect=check_database_health()
    return {"database":{"connected":healthy,"type":dialect},"gemini":get_gemini_service().get_status(),
            "exotel_auth_configured":bool(os.getenv("EXOTEL_WS_USER") and os.getenv("EXOTEL_WS_PASSWORD")),
            "active_voice_sessions":len(active),"checked_at":datetime.now(timezone.utc)}
