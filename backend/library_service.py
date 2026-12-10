"""Database query service for books, physical copies, branches, and library info.

Shared by both FastAPI REST endpoints and Gemini function-calling tools so
database logic remains decoupled from API routing and AI orchestration.
"""

from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from models import Book, BookCopy, LibraryInformation
from seed import BRANCH_METADATA

BRANCH_ALIASES: dict[str, str] = {
    "civil": "CIVIL",
    "civil engineering": "CIVIL",
    "ce": "CIVIL",
    "mech": "MECH",
    "mechanical": "MECH",
    "mechanical engineering": "MECH",
    "me": "MECH",
    "ds": "DS",
    "data science": "DS",
    "it": "IT",
    "information technology": "IT",
    "aiml": "AIML",
    "ai/ml": "AIML",
    "ai & ml": "AIML",
    "ai and ml": "AIML",
    "ai": "AIML",
    "artificial intelligence": "AIML",
    "artificial intelligence and machine learning": "AIML",
    "mba": "MBA",
    "management": "MBA",
    "business administration": "MBA",
    "master of business administration": "MBA",
    "eee": "EEE",
    "electrical": "EEE",
    "electrical engineering": "EEE",
    "electrical and electronics": "EEE",
    "electrical and electronics engineering": "EEE",
    "ece": "ECE",
    "electronics": "ECE",
    "electronics and communication": "ECE",
    "electronics and communication engineering": "ECE",
}


def normalize_branch(branch: str | None) -> str | None:
    """Normalize a branch name or abbreviation to its canonical code."""
    if not branch:
        return None
    cleaned = branch.strip().lower()
    if not cleaned:
        return None
    if cleaned in BRANCH_ALIASES:
        return BRANCH_ALIASES[cleaned]
    upper = cleaned.upper()
    if upper in BRANCH_METADATA:
        return upper
    return upper


def _summarize_copies(copies: list[BookCopy]) -> tuple[int, int, int, int, str]:
    """Compute (total, available, issued, reserved, primary_location) for copies."""
    total = len(copies)
    available = sum(1 for c in copies if c.availability_status == "AVAILABLE")
    issued = sum(1 for c in copies if c.availability_status == "ISSUED")
    reserved = sum(1 for c in copies if c.availability_status == "RESERVED")

    ref_copy = next((c for c in copies if c.availability_status == "AVAILABLE"), None)
    if ref_copy is None and copies:
        ref_copy = copies[0]

    location = (
        f"{ref_copy.floor}, Shelf {ref_copy.shelf_number}, Rack {ref_copy.rack_number}"
        if ref_copy
        else "Unassigned"
    )
    return total, available, issued, reserved, location


def _serialize_book_summary(book: Book) -> dict[str, Any]:
    """Serialize a Book ORM instance with aggregated copy counts."""
    total, available, issued, reserved, location = _summarize_copies(book.copies)
    return {
        "id": book.id,
        "title": book.title,
        "author": book.author,
        "isbn": book.isbn,
        "branch": book.branch,
        "category": book.category,
        "publisher": book.publisher,
        "publication_year": book.publication_year,
        "description": book.description,
        "total_copies": total,
        "available_copies": available,
        "issued_copies": issued,
        "reserved_copies": reserved,
        "shelf_location": location,
    }


def _serialize_copy(copy: BookCopy) -> dict[str, Any]:
    """Serialize an individual BookCopy ORM instance."""
    return {
        "copy_id": copy.id,
        "accession_number": copy.accession_number,
        "availability_status": copy.availability_status,
        "shelf_number": copy.shelf_number,
        "rack_number": copy.rack_number,
        "floor": copy.floor,
        "department": copy.department,
    }


def list_books_in_db(
    db: Session,
    branch: str | None = None,
    availability: str | None = None,
) -> list[dict[str, Any]]:
    """Return all books, optionally filtered by branch and availability."""
    stmt = select(Book).options(selectinload(Book.copies)).order_by(Book.branch, Book.title)
    norm_branch = normalize_branch(branch)
    if norm_branch:
        stmt = stmt.where(Book.branch == norm_branch)

    books = list(db.scalars(stmt).all())
    results = [_serialize_book_summary(book) for book in books]

    if availability:
        avail_filter = availability.strip().lower()
        if avail_filter == "available":
            results = [b for b in results if b["available_copies"] > 0]
        elif avail_filter == "unavailable":
            results = [b for b in results if b["available_copies"] == 0]

    return results


def search_books_in_db(
    db: Session,
    query: str,
    branch: str | None = None,
) -> list[dict[str, Any]]:
    """Search books by title, author, branch, category, or description."""
    cleaned = query.strip()
    if not cleaned:
        return []

    norm_branch = normalize_branch(branch)
    # Also check if the query itself is a branch alias (e.g., "Data Science")
    query_branch_match = BRANCH_ALIASES.get(cleaned.lower())

    terms = [t for t in cleaned.split() if t]
    stmt = select(Book).options(selectinload(Book.copies))
    if norm_branch:
        stmt = stmt.where(Book.branch == norm_branch)

    for term in terms:
        like_term = f"%{term}%"
        conditions = [
            Book.title.ilike(like_term),
            Book.author.ilike(like_term),
            Book.branch.ilike(like_term),
            Book.category.ilike(like_term),
            Book.description.ilike(like_term),
        ]
        if query_branch_match:
            conditions.append(Book.branch == query_branch_match)
        stmt = stmt.where(or_(*conditions))

    stmt = stmt.order_by(Book.title)
    books = list(db.scalars(stmt).all())
    return [_serialize_book_summary(book) for book in books]


def get_book_details_in_db(db: Session, book_id: int) -> dict[str, Any] | None:
    """Return full book details including all physical copy records."""
    stmt = select(Book).options(selectinload(Book.copies)).where(Book.id == book_id)
    book = db.scalar(stmt)
    if book is None:
        return None

    summary = _serialize_book_summary(book)
    summary["copies"] = [_serialize_copy(copy) for copy in book.copies]
    return summary


def get_book_availability_in_db(db: Session, book_id: int) -> dict[str, Any] | None:
    """Return total, available, issued, and reserved copy counts for a book."""
    stmt = select(Book).options(selectinload(Book.copies)).where(Book.id == book_id)
    book = db.scalar(stmt)
    if book is None:
        return None

    total, available, issued, reserved, _ = _summarize_copies(book.copies)
    return {
        "book_id": book.id,
        "title": book.title,
        "branch": book.branch,
        "total_copies": total,
        "available_copies": available,
        "issued_copies": issued,
        "reserved_copies": reserved,
    }


def get_book_location_in_db(db: Session, book_id: int) -> dict[str, Any] | None:
    """Return physical shelf, rack, and floor locations of available copies."""
    stmt = select(Book).options(selectinload(Book.copies)).where(Book.id == book_id)
    book = db.scalar(stmt)
    if book is None:
        return None

    available_copies = [
        _serialize_copy(copy)
        for copy in book.copies
        if copy.availability_status == "AVAILABLE"
    ]

    if available_copies:
        first = available_copies[0]
        message = (
            f"{len(available_copies)} copy/copies available at {first['floor']}, "
            f"Shelf {first['shelf_number']}, Rack {first['rack_number']} "
            f"({first['department']})."
        )
    else:
        message = (
            "All physical copies of this book are currently issued or reserved. "
            "No copies are available on the shelf right now."
        )

    return {
        "book_id": book.id,
        "title": book.title,
        "branch": book.branch,
        "available_count": len(available_copies),
        "available_locations": available_copies,
        "message": message,
    }


def get_branch_books_in_db(db: Session, branch: str) -> list[dict[str, Any]]:
    """Return all books belonging to the given branch (supports aliases)."""
    norm_branch = normalize_branch(branch)
    if not norm_branch:
        return []
    return list_books_in_db(db, branch=norm_branch)


def get_branches_summary_in_db(db: Session) -> list[dict[str, Any]]:
    """Return all branches with unique book counts and physical copy counts."""
    books = list(db.scalars(select(Book).options(selectinload(Book.copies))).all())

    stats: dict[str, dict[str, int]] = {
        code: {
            "book_count": 0,
            "total_copies": 0,
            "available_copies": 0,
            "issued_copies": 0,
            "reserved_copies": 0,
        }
        for code in BRANCH_METADATA
    }

    for book in books:
        if book.branch not in stats:
            stats[book.branch] = {
                "book_count": 0,
                "total_copies": 0,
                "available_copies": 0,
                "issued_copies": 0,
                "reserved_copies": 0,
            }
        total, available, issued, reserved, _ = _summarize_copies(book.copies)
        stats[book.branch]["book_count"] += 1
        stats[book.branch]["total_copies"] += total
        stats[book.branch]["available_copies"] += available
        stats[book.branch]["issued_copies"] += issued
        stats[book.branch]["reserved_copies"] += reserved

    return [
        {
            "branch": code,
            "branch_name": BRANCH_METADATA.get(code, {}).get("name", code),
            **counts,
        }
        for code, counts in stats.items()
    ]


def get_library_info_in_db(
    db: Session,
    information_type: str | None = None,
) -> list[dict[str, Any]]:
    """Return library rules, hours, holidays, and contact information."""
    from seed import SEED_LIBRARY_INFO
    demonstrations = set(SEED_LIBRARY_INFO)
    stmt = select(LibraryInformation).order_by(LibraryInformation.id)
    rows = list(db.scalars(stmt).all())

    if information_type and information_type.strip():
        needle = information_type.strip().lower().replace(" ", "_")
        filtered = [
            row
            for row in rows
            if needle in row.information_type.lower()
            or needle.replace("_", " ") in row.information_value.lower()
        ]
        rows = filtered

    return [
        {
            "id": row.id,
            "information_type": row.information_type,
            "information_value": (f"Demonstration policy, pending institutional verification: {row.information_value}"
                                  if (row.information_type,row.information_value) in demonstrations else row.information_value),
        }
        for row in rows
    ]
