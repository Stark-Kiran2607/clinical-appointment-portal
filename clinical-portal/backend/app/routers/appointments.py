from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_patient, require_doctor, get_current_user
from app.models import User, Slot, SlotStatus, Appointment, AppointmentStatus
from app.schemas import AppointmentCreate, AppointmentOut, AppointmentDetailOut

router = APIRouter(prefix="/appointments", tags=["appointments"])


# ---------------------------------------------------------------------------
# Patient endpoints
# ---------------------------------------------------------------------------

@router.post("", response_model=AppointmentOut, status_code=status.HTTP_201_CREATED)
def book_appointment(
    payload: AppointmentCreate,
    db: Session = Depends(get_db),
    current_patient: User = Depends(require_patient),
):
    """
    A patient requests a booking on a slot. The appointment is created as
    PENDING. The slot itself only becomes BOOKED once a doctor approves one
    of the requests against it, so several patients may hold PENDING
    requests on the same slot simultaneously until one is approved.
    """
    slot = db.query(Slot).filter(Slot.id == payload.slot_id).first()
    if not slot:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Slot not found")

    if slot.status != SlotStatus.AVAILABLE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This slot is no longer available",
        )

    duplicate = (
        db.query(Appointment)
        .filter(
            Appointment.slot_id == slot.id,
            Appointment.patient_id == current_patient.id,
            Appointment.status.in_([AppointmentStatus.PENDING, AppointmentStatus.APPROVED]),
        )
        .first()
    )
    if duplicate:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You already have an active request for this slot",
        )

    appointment = Appointment(
        slot_id=slot.id,
        patient_id=current_patient.id,
        doctor_id=slot.doctor_id,
        status=AppointmentStatus.PENDING,
    )
    db.add(appointment)
    db.commit()
    db.refresh(appointment)
    return appointment


@router.get("/me", response_model=List[AppointmentDetailOut])
def list_my_appointments(
    db: Session = Depends(get_db),
    current_patient: User = Depends(require_patient),
):
    """Patients view all of their own appointment requests, any status."""
    return (
        db.query(Appointment)
        .filter(Appointment.patient_id == current_patient.id)
        .order_by(Appointment.created_at.desc())
        .all()
    )


@router.patch("/{appointment_id}/cancel", response_model=AppointmentOut)
def cancel_appointment(
    appointment_id: str,
    db: Session = Depends(get_db),
    current_patient: User = Depends(require_patient),
):
    """A patient may cancel only their own, still-PENDING appointment."""
    appointment = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appointment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")

    if appointment.patient_id != current_patient.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your appointment")

    if appointment.status != AppointmentStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot cancel an appointment with status {appointment.status.value}",
        )

    appointment.status = AppointmentStatus.CANCELLED
    db.commit()
    db.refresh(appointment)
    return appointment


# ---------------------------------------------------------------------------
# Doctor endpoints
# ---------------------------------------------------------------------------

@router.get("/doctor", response_model=List[AppointmentDetailOut])
def list_requests_for_doctor(
    status_filter: Optional[AppointmentStatus] = None,
    db: Session = Depends(get_db),
    current_doctor: User = Depends(require_doctor),
):
    """Doctors view appointment requests made against their own slots."""
    query = db.query(Appointment).filter(Appointment.doctor_id == current_doctor.id)
    if status_filter:
        query = query.filter(Appointment.status == status_filter)
    return query.order_by(Appointment.created_at.desc()).all()


@router.patch("/{appointment_id}/approve", response_model=AppointmentOut)
def approve_appointment(
    appointment_id: str,
    db: Session = Depends(get_db),
    current_doctor: User = Depends(require_doctor),
):
    """
    Approve a PENDING request. Only the owning doctor may do this.
    Approving locks the slot (BOOKED) and auto-rejects any other
    still-PENDING requests on the same slot, since a slot can only be
    approved for one patient.
    """
    appointment = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appointment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")

    if appointment.doctor_id != current_doctor.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your appointment")

    if appointment.status != AppointmentStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot approve an appointment with status {appointment.status.value}",
        )

    slot = db.query(Slot).filter(Slot.id == appointment.slot_id).first()
    if slot.status != SlotStatus.AVAILABLE:
        # Should not normally happen, but guards against race conditions.
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Slot is no longer available",
        )

    appointment.status = AppointmentStatus.APPROVED
    slot.status = SlotStatus.BOOKED

    other_pending = (
        db.query(Appointment)
        .filter(
            Appointment.slot_id == slot.id,
            Appointment.id != appointment.id,
            Appointment.status == AppointmentStatus.PENDING,
        )
        .all()
    )
    for other in other_pending:
        other.status = AppointmentStatus.REJECTED

    db.commit()
    db.refresh(appointment)
    return appointment


@router.patch("/{appointment_id}/reject", response_model=AppointmentOut)
def reject_appointment(
    appointment_id: str,
    db: Session = Depends(get_db),
    current_doctor: User = Depends(require_doctor),
):
    """Reject a PENDING request. The slot stays AVAILABLE for others."""
    appointment = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appointment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")

    if appointment.doctor_id != current_doctor.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your appointment")

    if appointment.status != AppointmentStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot reject an appointment with status {appointment.status.value}",
        )

    appointment.status = AppointmentStatus.REJECTED
    db.commit()
    db.refresh(appointment)
    return appointment
