"""Demo book reservation service using SQLite/SQLAlchemy transactions."""

import threading
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from models import Book, BookCopy, DemoReservation

ACTIVE_STATUSES = {"PENDING", "CONFIRMED"}
_RES_LOCK = threading.Lock()


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _serialize_reservation(db: Session, res: DemoReservation) -> dict[str, Any]:
    book = db.get(Book, res.book_id)
    copy = db.get(BookCopy, res.copy_id) if res.copy_id else None
    return {
        "reservation_id": res.reservation_id,
        "student_id": res.student_id,
        "book_id": res.book_id,
        "book_title": book.title if book else "Unknown Book",
        "book_author": book.author if book else "",
        "book_branch": book.branch if book else "",
        "copy_id": res.copy_id,
        "accession_number": copy.accession_number if copy else None,
        "shelf_location": (
            f"{copy.floor}, Shelf {copy.shelf_number}, Rack {copy.rack_number}"
            if copy
            else None
        ),
        "status": res.status,
        "requested_at": res.requested_at,
        "updated_at": res.updated_at,
        "cancellation_reason": res.cancellation_reason,
    }


def create_demo_reservation(
    db: Session,
    student_id: str,
    book_id: int,
) -> tuple[bool, dict[str, Any]]:
    """Create a PENDING demo reservation if copies are available and no duplicate exists."""
    sid = (student_id or "student").strip() or "student"
    with _RES_LOCK:
        book = db.get(Book, book_id)
        if book is None:
            return False, {"error": f"Book ID {book_id} was not found."}

        existing = db.scalar(
            select(DemoReservation).where(
                DemoReservation.student_id == sid,
                DemoReservation.book_id == book_id,
                DemoReservation.status.in_(ACTIVE_STATUSES),
            )
        )
        if existing is not None:
            return False, {
                "error": (
                    f"You already have an active {existing.status} demo reservation "
                    f"({existing.reservation_id}) for '{book.title}'."
                ),
                "existing_reservation_id": existing.reservation_id,
            }

        available_copies = int(
            db.scalar(
                select(func.count(BookCopy.id)).where(
                    BookCopy.book_id == book_id,
                    BookCopy.availability_status == "AVAILABLE",
                )
            )
            or 0
        )
        pending_unassigned = int(
            db.scalar(
                select(func.count(DemoReservation.id)).where(
                    DemoReservation.book_id == book_id,
                    DemoReservation.status == "PENDING",
                    DemoReservation.copy_id.is_(None),
                )
            )
            or 0
        )
        if available_copies - pending_unassigned <= 0:
            return False, {
                "error": f"No available copies of '{book.title}' remain to reserve right now."
            }

        now = _utc_now()
        res = DemoReservation(
            reservation_id=f"RES-{uuid.uuid4().hex[:8].upper()}",
            student_id=sid,
            book_id=book_id,
            copy_id=None,
            status="PENDING",
            requested_at=now,
            updated_at=now,
        )
        db.add(res)
        db.commit()
        db.refresh(res)
        return True, _serialize_reservation(db, res)


def list_student_reservations(db: Session, student_id: str) -> list[dict[str, Any]]:
    sid = (student_id or "student").strip() or "student"
    rows = list(
        db.scalars(
            select(DemoReservation)
            .where(DemoReservation.student_id == sid)
            .order_by(DemoReservation.requested_at.desc(), DemoReservation.id.desc())
        ).all()
    )
    return [_serialize_reservation(db, r) for r in rows]


def cancel_demo_reservation(
    db: Session,
    reservation_id: str,
    actor_id: str,
    *,
    is_admin: bool = False,
    reason: str | None = None,
) -> tuple[bool, dict[str, Any] | str]:
    with _RES_LOCK:
        res = db.scalar(
            select(DemoReservation).where(
                DemoReservation.reservation_id == reservation_id.strip().upper()
            )
        )
        if res is None:
            return False, f"Reservation '{reservation_id}' was not found."
        if not is_admin and res.student_id != actor_id:
            return False, "You are not authorized to cancel this reservation."
        if res.status not in ACTIVE_STATUSES:
            return False, f"Reservation cannot be cancelled from status '{res.status}'."

        if res.copy_id is not None:
            copy = db.get(BookCopy, res.copy_id)
            if copy is not None and copy.availability_status == "RESERVED":
                copy.availability_status = "AVAILABLE"

        res.status = "CANCELLED"
        res.updated_at = _utc_now()
        res.cancellation_reason = (
            reason or ("Cancelled by librarian." if is_admin else "Cancelled by demo student.")
        ).strip()[:250]
        db.commit()
        return True, _serialize_reservation(db, res)


def list_all_reservations(
    db: Session,
    status_filter: str | None = None,
    search: str | None = None,
) -> list[dict[str, Any]]:
    stmt = select(DemoReservation).order_by(
        DemoReservation.requested_at.desc(), DemoReservation.id.desc()
    )
    if status_filter and status_filter.strip().upper() != "ALL":
        stmt = stmt.where(DemoReservation.status == status_filter.strip().upper())

    rows = [_serialize_reservation(db, r) for r in db.scalars(stmt).all()]
    if search and search.strip():
        q = search.strip().lower()
        rows = [
            r
            for r in rows
            if q in r["reservation_id"].lower()
            or q in r["student_id"].lower()
            or q in r["book_title"].lower()
        ]
    return rows


def decide_demo_reservation(
    db: Session,
    reservation_id: str,
    approve: bool,
    copy_id: int | None = None,
    reason: str | None = None,
) -> tuple[bool, dict[str, Any] | str]:
    with _RES_LOCK:
        res = db.scalar(
            select(DemoReservation).where(
                DemoReservation.reservation_id == reservation_id.strip().upper()
            )
        )
        if res is None:
            return False, f"Reservation '{reservation_id}' was not found."
        if res.status != "PENDING":
            return False, f"Only PENDING reservations can be decided (current: {res.status})."

        if not approve:
            res.status = "CANCELLED"
            res.updated_at = _utc_now()
            res.cancellation_reason = (reason or "Rejected by librarian.").strip()[:250]
            db.commit()
            return True, _serialize_reservation(db, res)

        target_copy: BookCopy | None = None
        if copy_id is not None:
            target_copy = db.get(BookCopy, copy_id)
            if target_copy is None or target_copy.book_id != res.book_id:
                return False, "Selected copy does not belong to the reserved book."
            if target_copy.availability_status != "AVAILABLE":
                return False, f"Copy {target_copy.accession_number} is not AVAILABLE."
        else:
            target_copy = db.scalar(
                select(BookCopy)
                .where(
                    BookCopy.book_id == res.book_id,
                    BookCopy.availability_status == "AVAILABLE",
                )
                .order_by(BookCopy.id.asc())
                .limit(1)
            )
            if target_copy is None:
                return False, "No AVAILABLE copy is free to assign."

        target_copy.availability_status = "RESERVED"
        res.copy_id = target_copy.id
        res.status = "CONFIRMED"
        res.updated_at = _utc_now()
        db.commit()
        return True, _serialize_reservation(db, res)
