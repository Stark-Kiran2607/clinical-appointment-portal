import { useEffect, useState } from 'react';
import { api } from '../api/client';

const STATUS_CLASS = {
  PENDING: 'badge-pending',
  APPROVED: 'badge-approved',
  REJECTED: 'badge-rejected',
  CANCELLED: 'badge-cancelled',
};

function toLocalInputValue(date) {
  const pad = (n) => String(n).padStart(2, '0');
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

function formatSlot(slot) {
  if (!slot) return '—';
  const start = new Date(slot.start_time);
  const end = new Date(slot.end_time);
  return `${start.toLocaleDateString()} · ${start.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })} - ${end.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}`;
}

export default function DoctorDashboard() {
  const [slots, setSlots] = useState([]);
  const [requests, setRequests] = useState([]);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [busyId, setBusyId] = useState(null);

  const defaultStart = new Date(Date.now() + 60 * 60 * 1000);
  const defaultEnd = new Date(defaultStart.getTime() + 30 * 60 * 1000);
  const [startTime, setStartTime] = useState(toLocalInputValue(defaultStart));
  const [endTime, setEndTime] = useState(toLocalInputValue(defaultEnd));

  const loadAll = () => {
    api.listMySlots().then(setSlots).catch((err) => setError(err.message));
    api.listDoctorRequests().then(setRequests).catch((err) => setError(err.message));
  };

  useEffect(loadAll, []);

  const handleCreateSlot = async (e) => {
    e.preventDefault();
    setError('');
    setMessage('');
    try {
      await api.createSlot({
        start_time: new Date(startTime).toISOString(),
        end_time: new Date(endTime).toISOString(),
      });
      setMessage('Slot created.');
      loadAll();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleDecision = async (id, action) => {
    setBusyId(id);
    setError('');
    try {
      if (action === 'approve') await api.approveAppointment(id);
      else await api.rejectAppointment(id);
      loadAll();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div>
      <h2>Doctor Dashboard</h2>
      {error && <div className="error-banner">{error}</div>}
      {message && <div className="success-banner">{message}</div>}

      <section className="card">
        <h3>Create a new slot</h3>
        <form className="inline-form" onSubmit={handleCreateSlot}>
          <label>Start
            <input type="datetime-local" value={startTime} onChange={(e) => setStartTime(e.target.value)} required />
          </label>
          <label>End
            <input type="datetime-local" value={endTime} onChange={(e) => setEndTime(e.target.value)} required />
          </label>
          <button type="submit">Add slot</button>
        </form>
      </section>

      <section>
        <h3>My Slots</h3>
        {slots.length === 0 ? <p>No slots created yet.</p> : (
          <table className="table">
            <thead><tr><th>Time</th><th>Status</th></tr></thead>
            <tbody>
              {slots.map((s) => (
                <tr key={s.id}>
                  <td>{formatSlot(s)}</td>
                  <td><span className={`badge ${s.status === 'AVAILABLE' ? 'badge-approved' : 'badge-pending'}`}>{s.status}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>

      <section>
        <h3>Appointment Requests</h3>
        {requests.length === 0 ? <p>No appointment requests yet.</p> : (
          <table className="table">
            <thead><tr><th>Slot</th><th>Status</th><th>Requested</th><th></th></tr></thead>
            <tbody>
              {requests.map((r) => (
                <tr key={r.id}>
                  <td>{formatSlot(r.slot)}</td>
                  <td><span className={`badge ${STATUS_CLASS[r.status]}`}>{r.status}</span></td>
                  <td>{new Date(r.created_at).toLocaleString()}</td>
                  <td>
                    {r.status === 'PENDING' && (
                      <div className="action-row">
                        <button disabled={busyId === r.id} onClick={() => handleDecision(r.id, 'approve')}>Approve</button>
                        <button className="btn-danger" disabled={busyId === r.id} onClick={() => handleDecision(r.id, 'reject')}>Reject</button>
                      </div>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </div>
  );
}
