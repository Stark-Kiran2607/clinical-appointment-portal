import { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { api } from '../api/client';

function formatSlot(slot) {
  const start = new Date(slot.start_time);
  const end = new Date(slot.end_time);
  return `${start.toLocaleDateString()} · ${start.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })} - ${end.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}`;
}

export default function DoctorSlots() {
  const { doctorId } = useParams();
  const [slots, setSlots] = useState([]);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(true);
  const [bookingId, setBookingId] = useState(null);

  const loadSlots = () => {
    setLoading(true);
    api.getDoctorSlots(doctorId)
      .then(setSlots)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  };

  useEffect(loadSlots, [doctorId]);

  const handleBook = async (slotId) => {
    setError('');
    setMessage('');
    setBookingId(slotId);
    try {
      await api.bookAppointment(slotId);
      setMessage('Request sent! You can track its status under "My Appointments".');
      loadSlots();
    } catch (err) {
      setError(err.message);
    } finally {
      setBookingId(null);
    }
  };

  return (
    <div>
      <Link to="/doctors" className="back-link">&larr; Back to doctors</Link>
      <h2>Available Slots</h2>
      {error && <div className="error-banner">{error}</div>}
      {message && <div className="success-banner">{message}</div>}
      {loading ? (
        <p>Loading slots…</p>
      ) : slots.length === 0 ? (
        <p>No available slots for this doctor right now.</p>
      ) : (
        <div className="grid">
          {slots.map((slot) => (
            <div key={slot.id} className="card slot-card">
              <p className="slot-time">{formatSlot(slot)}</p>
              <button onClick={() => handleBook(slot.id)} disabled={bookingId === slot.id}>
                {bookingId === slot.id ? 'Booking…' : 'Request this slot'}
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
