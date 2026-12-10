"""Demo reservation endpoints for Student Portal and Librarian Staff Portal."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from auth import require_admin, require_student
from database import get_db
from models import (
    ReservationCancelRequest,
    ReservationCreateRequest,
    ReservationDecisionRequest,
    ReservationResponse,
)
from reservations import (
    cancel_demo_reservation,
    create_demo_reservation,
    decide_demo_reservation,
    list_all_reservations,
    list_student_reservations,
)

student_res_router = APIRouter(prefix="/api/student", tags=["Student Demo Reservations"])
admin_res_router = APIRouter(prefix="/api/admin", tags=["Librarian Reservations"])


@student_res_router.get("/reservations", response_model=list[ReservationResponse])
def get_my_demo_reservations(
    student_id: str = Depends(require_student),
    db: Session = Depends(get_db),
) -> list[dict]:
    """Return demo reservations belonging to the logged-in demo student."""
    return list_student_reservations(db, student_id=student_id)


@student_res_router.post(
    "/reservations",
    response_model=ReservationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_my_demo_reservation(
    payload: ReservationCreateRequest,
    student_id: str = Depends(require_student),
    db: Session = Depends(get_db),
) -> dict:
    """Create a demo reservation for an available book."""
    ok, result = create_demo_reservation(db, student_id=student_id, book_id=payload.book_id)
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result.get("error", "Unable to create demo reservation."),
        )
    return result


@student_res_router.post(
    "/reservations/{reservation_id}/cancel",
    response_model=ReservationResponse,
)
def cancel_my_demo_reservation(
    reservation_id: str,
    payload: ReservationCancelRequest | None = None,
    student_id: str = Depends(require_student),
    db: Session = Depends(get_db),
) -> dict:
    """Cancel an active demo reservation belonging to the logged-in demo student."""
    ok, result = cancel_demo_reservation(
        db,
        reservation_id=reservation_id,
        actor_id=student_id,
        is_admin=False,
        reason=payload.reason if payload else None,
    )
    if not ok:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(result))
    return result  # type: ignore[return-value]


@admin_res_router.get(
    "/reservations",
    response_model=list[ReservationResponse],
    dependencies=[Depends(require_admin)],
)
def admin_list_demo_reservations(
    status_filter: str | None = Query(default=None, alias="status"),
    q: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[dict]:
    """List all demo reservations for librarian approval/rejection."""
    return list_all_reservations(db, status_filter=status_filter, search=q)


@admin_res_router.post(
    "/reservations/{reservation_id}/decision",
    response_model=ReservationResponse,
    dependencies=[Depends(require_admin)],
)
def admin_decide_demo_reservation(
    reservation_id: str,
    payload: ReservationDecisionRequest,
    db: Session = Depends(get_db),
) -> dict:
    """Approve (CONFIRMED + assign available copy) or reject (CANCELLED) a demo reservation."""
    ok, result = decide_demo_reservation(
        db,
        reservation_id=reservation_id,
        approve=payload.approve,
        copy_id=payload.copy_id,
        reason=payload.reason,
    )
    if not ok:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(result))
    return result  # type: ignore[return-value]
