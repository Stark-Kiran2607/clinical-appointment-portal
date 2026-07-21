# Clinical Appointment Portal

A simple full-stack appointment booking system for patients and doctors.

- **Backend:** Python (FastAPI) + SQLAlchemy + PostgreSQL
- **Frontend:** React (Vite)
- **Auth:** JWT bearer tokens, bcrypt-hashed passwords

---

## 1. Project Structure

```
clinical-portal/
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI app, CORS, router wiring
│   │   ├── config.py          # Settings from environment (.env)
│   │   ├── database.py        # SQLAlchemy engine/session
│   │   ├── models.py          # User, Slot, Appointment ORM models + enums
│   │   ├── schemas.py         # Pydantic request/response models
│   │   ├── security.py        # Password hashing + JWT create/verify
│   │   ├── deps.py            # get_current_user, role guards
│   │   └── routers/
│   │       ├── auth.py        # register / login
│   │       ├── doctors.py     # list doctors, view a doctor's open slots
│   │       ├── slots.py       # doctor creates/lists own slots
│   │       └── appointments.py# booking, cancel, approve, reject
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── api/client.js      # fetch wrapper, attaches JWT
│   │   ├── context/AuthContext.jsx
│   │   ├── pages/             # Login, Register, DoctorList, DoctorSlots,
│   │   │                      # MyAppointments, DoctorDashboard
│   │   ├── App.jsx            # routes + role-based route guards
│   │   └── index.css
│   ├── package.json
│   └── .env.example
├── docker-compose.yml          # Postgres + backend for local dev
└── README.md
```

---

## 2. Setup Instructions

### Option A — Docker Compose (backend + Postgres)

```bash
cd clinical-portal
docker compose up --build
```

This starts Postgres on `5432` and the API on `http://localhost:8000`
(docs at `http://localhost:8000/docs`). Then run the frontend separately (Option B, frontend part).

### Option B — Manual setup

**Prerequisites:** Python 3.11+, Node.js 18+, PostgreSQL 14+ running locally.

**Backend**

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# edit .env: set DATABASE_URL to your local Postgres connection string
# e.g. postgresql://postgres:postgres@localhost:5432/clinical_portal
# make sure the clinical_portal database already exists:
#   createdb clinical_portal

uvicorn app.main:app --reload
```

Tables are created automatically on startup (`Base.metadata.create_all`).
The API is now live at `http://localhost:8000`, with interactive Swagger
docs at `http://localhost:8000/docs`.

**Frontend**

```bash
cd frontend
npm install
cp .env.example .env
# VITE_API_URL should point at the backend, default http://localhost:8000

npm run dev
```

Open `http://localhost:5173`.

### Trying it out

1. Register one user with role `DOCTOR` and one with role `PATIENT`.
2. As the doctor, go to **Dashboard** and create a few slots.
3. As the patient, go to **Find a Doctor**, open the doctor, and request a slot.
4. As the doctor, go back to **Dashboard → Appointment Requests** and approve/reject.
5. As the patient, check **My Appointments** to see the updated status, or cancel while still PENDING.

---

## 3. API Endpoints

All endpoints are prefixed with the backend's base URL (e.g. `http://localhost:8000`).
Protected endpoints require an `Authorization: Bearer <token>` header.

### Auth

| Method | Path             | Auth | Description |
|--------|------------------|------|--------------|
| POST   | `/auth/register` | No   | Create a user. Body: `{ name, email, password, role }`, role ∈ `PATIENT`/`DOCTOR`. Email must be unique. |
| POST   | `/auth/login`    | No   | Body: `{ email, password }`. Returns `{ access_token, token_type, user }`. |

### Doctors (any authenticated user)

| Method | Path                       | Auth | Description |
|--------|----------------------------|------|--------------|
| GET    | `/doctors`                 | Yes  | List all doctors. |
| GET    | `/doctors/{doctor_id}/slots` | Yes | List that doctor's `AVAILABLE` slots only. |

### Slots (doctor only)

| Method | Path         | Auth   | Description |
|--------|--------------|--------|--------------|
| POST   | `/slots`     | Doctor | Create a slot. Body: `{ start_time, end_time }` (ISO 8601). Defaults to `AVAILABLE`. |
| GET    | `/slots/me`  | Doctor | List all of the current doctor's slots, any status. |

### Appointments

| Method | Path                              | Auth    | Description |
|--------|-----------------------------------|---------|--------------|
| POST   | `/appointments`                   | Patient | Book a slot. Body: `{ slot_id }`. Creates a `PENDING` request. Fails if the slot isn't `AVAILABLE`. |
| GET    | `/appointments/me`                 | Patient | List the current patient's own appointment requests (all statuses). |
| PATCH  | `/appointments/{id}/cancel`        | Patient | Cancel own appointment. Only allowed while `PENDING`. |
| GET    | `/appointments/doctor`             | Doctor  | List requests against the current doctor's slots. Optional `?status_filter=PENDING` query param. |
| PATCH  | `/appointments/{id}/approve`       | Doctor  | Approve a `PENDING` request for one of their own slots. Locks the slot and auto-rejects other pending requests on it. |
| PATCH  | `/appointments/{id}/reject`        | Doctor  | Reject a `PENDING` request for one of their own slots. Slot stays available. |

Full interactive documentation (with request/response schemas) is auto-generated
by FastAPI at `/docs` (Swagger UI) and `/redoc`.

---

## 4. Design Decisions & Notes

**Data model.** Three tables: `users`, `slots`, `appointments`.
- A `Slot` belongs to one doctor and has its own status: `AVAILABLE` or `BOOKED`.
  It is intentionally decoupled from appointment status, because multiple
  patients may hold competing `PENDING` requests on the same slot before a
  doctor decides — the slot itself is only locked (`BOOKED`) once one of those
  requests is `APPROVED`.
- An `Appointment` links a patient, a doctor, and a slot, and carries its own
  lifecycle status: `PENDING → APPROVED | REJECTED`, or `PENDING → CANCELLED`.
  Doctor/patient/slot ids are denormalized onto the appointment row (rather
  than only reachable via the slot) to make authorization checks and doctor
  queries (`WHERE doctor_id = ...`) simple single-table filters.

**State machine enforcement.** All transition rules are enforced server-side,
in `routers/appointments.py`, by checking `appointment.status == PENDING`
before any transition:
- Cancel: only the owning patient, only from `PENDING`.
- Approve/Reject: only the owning doctor, only from `PENDING`. Since every
  transition requires the current state to be `PENDING`, it's structurally
  impossible to approve a rejected/cancelled appointment or vice versa —
  once a row leaves `PENDING` it is a dead end for further status changes.
- Approving one request on a slot sets the slot to `BOOKED` and
  auto-rejects any other still-`PENDING` requests on that same slot in the
  same transaction, guaranteeing a slot is never double-approved.
- Booking is blocked outright if the slot is not `AVAILABLE`, and a patient
  cannot hold two simultaneous active (`PENDING`/`APPROVED`) requests on the
  same slot.

**Auth.** Passwords are hashed with bcrypt via `passlib`. Login issues a JWT
(`python-jose`) containing the user id (`sub`) and role, expiring after a
configurable interval. `get_current_user` decodes/validates the token and
loads the user on every protected request; `require_patient` / `require_doctor`
dependencies additionally enforce role-based access at the route level (e.g.
a patient cannot hit `POST /slots`).

**Why FastAPI + SQLAlchemy without an ORM-heavy framework choice like Django:**
keeps the surface area small and every business rule explicit and readable in
one file per resource, which matches the "focus on code structure" goal of
this exercise.

**Schema creation.** For simplicity, tables are created via
`Base.metadata.create_all()` on startup rather than Alembic migrations. For a
production system, this should be replaced with proper versioned migrations.

**Frontend structure.** A single `AuthContext` holds the current user and
token (persisted in `localStorage`); a thin `api/client.js` wrapper attaches
the bearer token to every request. Routes are guarded by role
(`ProtectedRoute` in `App.jsx`) so patients and doctors only see their own
relevant screens.

**Possible extensions (out of scope here):** slot recurrence/templates,
doctor specialties/search filters, email notifications on status change,
pagination, refresh tokens, and audit history of status transitions.
