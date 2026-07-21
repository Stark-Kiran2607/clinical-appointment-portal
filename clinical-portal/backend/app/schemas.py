from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, ConfigDict

from app.models import UserRole, SlotStatus, AppointmentStatus




class UserRegister(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    role: UserRole


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    email: EmailStr
    role: UserRole
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut



class SlotCreate(BaseModel):
    start_time: datetime
    end_time: datetime


class SlotOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    doctor_id: str
    start_time: datetime
    end_time: datetime
    status: SlotStatus


class DoctorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    email: EmailStr




class AppointmentCreate(BaseModel):
    slot_id: str


class AppointmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    slot_id: str
    patient_id: str
    doctor_id: str
    status: AppointmentStatus
    created_at: datetime
    updated_at: datetime


class AppointmentDetailOut(AppointmentOut):
    slot: Optional[SlotOut] = None
    patient: Optional[UserOut] = None
    doctor: Optional[UserOut] = None
