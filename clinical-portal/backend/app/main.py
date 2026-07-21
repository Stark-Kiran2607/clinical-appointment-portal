from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine
from app.routers import auth, doctors, slots, appointments


Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Clinical Appointment Portal API",
    description="Book and manage appointments between patients and doctors.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten this in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(doctors.router)
app.include_router(slots.router)
app.include_router(appointments.router)


@app.get("/health", tags=["health"])
def health_check():
    return {"status": "ok"}
