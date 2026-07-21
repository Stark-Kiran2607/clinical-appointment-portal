import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    Column, String, DateTime, ForeignKey, Enum as SAEnum, UniqueConstraint
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


def gen_uuid():
    return str(uuid.uuid4())


class UserRole(str, enum.Enum):
    PATIENT = "PATIENT"
    DOCTOR = "DOCTOR"


class SlotStatus(str, enum.Enum):
    AVAILABLE = "AVAILABLE"   
    BOOKED = "BOOKED"         


class AppointmentStatus(str, enum.Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"


class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    name = Column(String, nullable=False)
    email = Column(String, nullable=False, unique=True, index=True)
    password_hash = Column(String, nullable=False)
    role = Column(SAEnum(UserRole, name="user_role"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    slots = relationship("Slot", back_populates="doctor", cascade="all, delete-orphan")
    appointments_as_patient = relationship(
        "Appointment", back_populates="patient",
        foreign_keys="Appointment.patient_id", cascade="all, delete-orphan"
    )


class Slot(Base):
    __tablename__ = "slots"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    doctor_id = Column(UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    status = Column(SAEnum(SlotStatus, name="slot_status"), nullable=False, default=SlotStatus.AVAILABLE)
    created_at = Column(DateTime, default=datetime.utcnow)

    doctor = relationship("User", back_populates="slots")
    appointments = relationship("Appointment", back_populates="slot", cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint("doctor_id", "start_time", name="uq_doctor_slot_start"),
    )


class Appointment(Base):
    __tablename__ = "appointments"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    slot_id = Column(UUID(as_uuid=False), ForeignKey("slots.id", ondelete="CASCADE"), nullable=False)
    patient_id = Column(UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    doctor_id = Column(UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    status = Column(SAEnum(AppointmentStatus, name="appointment_status"), nullable=False,
                     default=AppointmentStatus.PENDING)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    slot = relationship("Slot", back_populates="appointments")
    patient = relationship("User", back_populates="appointments_as_patient", foreign_keys=[patient_id])
    doctor = relationship("User", foreign_keys=[doctor_id])
