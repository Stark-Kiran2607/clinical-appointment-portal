import { useEffect, useState } from 'react';
import { api } from '../api/client';

const STATUS_CLASS = {
  PENDING: 'badge-pending',
  APPROVED: 'badge-approved',
  REJECTED: 'badge-rejected',
  CANCELLED: 'badge-cancelled',
};

function formatSlot(slot) {
  if (!slot) return '—';
  const start = new Date(slot.start_time);
  const end = new Date(slot.end_time);
  return `${start.toLocaleDateString()} · ${start.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })} - ${end.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}`;
}

export default function MyAppointments() {
  const [appointments, setAppointments] = useState([]);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState(null);

  const load = () => {
    setLoading(true);
    api.listMyAppointments()
      .then(setAppointments)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  };

  useEffect(load, []);

  const handleCancel = async (id) => {
    setBusyId(id);
    setError('');
    try {
      await api.cancelAppointment(id);
      load();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyId(null);
    }
  };

  if (loading) return <p>Loading your appointments…</p>;

  return (
    <div>
      <h2>My Appointments</h2>
      {error && <div className="error-banner">{error}</div>}
      {appointments.length === 0 ? (
        <p>You haven't requested any appointments yet.</p>
      ) : (
        <table className="table">
          <thead>
            <tr>
              <th>Slot</th>
              <th>Status</th>
              <th>Requested</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {appointments.map((appt) => (
              <tr key={appt.id}>
                <td>{formatSlot(appt.slot)}</td>
                <td><span className={`badge ${STATUS_CLASS[appt.status]}`}>{appt.status}</span></td>
                <td>{new Date(appt.created_at).toLocaleString()}</td>
                <td>
                  {appt.status === 'PENDING' && (
                    <button
                      className="btn-danger"
                      onClick={() => handleCancel(appt.id)}
                      disabled={busyId === appt.id}
                    >
                      {busyId === appt.id ? 'Cancelling…' : 'Cancel'}
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
