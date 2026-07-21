import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api/client';

export default function DoctorList() {
  const [doctors, setDoctors] = useState([]);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.listDoctors()
      .then(setDoctors)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <p>Loading doctors…</p>;

  return (
    <div>
      <h2>Find a Doctor</h2>
      {error && <div className="error-banner">{error}</div>}
      {doctors.length === 0 && !error && <p>No doctors have registered yet.</p>}
      <div className="grid">
        {doctors.map((doc) => (
          <div key={doc.id} className="card doctor-card">
            <h3>Dr. {doc.name}</h3>
            <p className="muted">{doc.email}</p>
            <Link to={`/doctors/${doc.id}`} className="btn-link">View available slots</Link>
          </div>
        ))}
      </div>
    </div>
  );
}
