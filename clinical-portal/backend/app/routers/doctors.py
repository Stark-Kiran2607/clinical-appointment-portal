from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import User, UserRole, Slot, SlotStatus
from app.schemas import DoctorOut, SlotOut

router = APIRouter(prefix="/doctors", tags=["doctors"])


@router.get("", response_model=List[DoctorOut])
def list_doctors(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Any authenticated user can browse the list of doctors."""
    return db.query(User).filter(User.role == UserRole.DOCTOR).all()


@router.get("/{doctor_id}/slots", response_model=List[SlotOut])
def get_doctor_available_slots(
    doctor_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List AVAILABLE slots for a given doctor, for patients to choose from."""
    doctor = db.query(User).filter(User.id == doctor_id, User.role == UserRole.DOCTOR).first()
    if not doctor:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Doctor not found")

    slots = (
        db.query(Slot)
        .filter(Slot.doctor_id == doctor_id, Slot.status == SlotStatus.AVAILABLE)
        .order_by(Slot.start_time)
        .all()
    )
    return slots
