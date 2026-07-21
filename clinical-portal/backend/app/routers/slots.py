from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_doctor
from app.models import User, Slot
from app.schemas import SlotCreate, SlotOut

router = APIRouter(prefix="/slots", tags=["slots"])


@router.post("", response_model=SlotOut, status_code=status.HTTP_201_CREATED)
def create_slot(
    payload: SlotCreate,
    db: Session = Depends(get_db),
    current_doctor: User = Depends(require_doctor),
):
    """Doctors create their own available appointment slots."""
    if payload.end_time <= payload.start_time:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="end_time must be after start_time",
        )

    clash = (
        db.query(Slot)
        .filter(Slot.doctor_id == current_doctor.id, Slot.start_time == payload.start_time)
        .first()
    )
    if clash:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A slot with this start time already exists",
        )

    slot = Slot(
        doctor_id=current_doctor.id,
        start_time=payload.start_time,
        end_time=payload.end_time,
    )
    db.add(slot)
    db.commit()
    db.refresh(slot)
    return slot


@router.get("/me", response_model=List[SlotOut])
def list_my_slots(
    db: Session = Depends(get_db),
    current_doctor: User = Depends(require_doctor),
):
    """Doctors view all of their own slots (available and booked)."""
    return (
        db.query(Slot)
        .filter(Slot.doctor_id == current_doctor.id)
        .order_by(Slot.start_time)
        .all()
    )
