const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

function getToken() {
  return localStorage.getItem('token');
}

async function request(path, { method = 'GET', body, auth = true } = {}) {
  const headers = { 'Content-Type': 'application/json' };
  if (auth) {
    const token = getToken();
    if (token) headers['Authorization'] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_URL}${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });

  let data = null;
  try {
    data = await res.json();
  } catch (_) {
    // no JSON body
  }

  if (!res.ok) {
    const message = (data && (data.detail || data.message)) || `Request failed (${res.status})`;
    throw new Error(typeof message === 'string' ? message : JSON.stringify(message));
  }

  return data;
}

export const api = {
  register: (payload) => request('/auth/register', { method: 'POST', body: payload, auth: false }),
  login: (payload) => request('/auth/login', { method: 'POST', body: payload, auth: false }),

  listDoctors: () => request('/doctors'),
  getDoctorSlots: (doctorId) => request(`/doctors/${doctorId}/slots`),

  createSlot: (payload) => request('/slots', { method: 'POST', body: payload }),
  listMySlots: () => request('/slots/me'),

  bookAppointment: (slotId) => request('/appointments', { method: 'POST', body: { slot_id: slotId } }),
  listMyAppointments: () => request('/appointments/me'),
  cancelAppointment: (id) => request(`/appointments/${id}/cancel`, { method: 'PATCH' }),

  listDoctorRequests: () => request('/appointments/doctor'),
  approveAppointment: (id) => request(`/appointments/${id}/approve`, { method: 'PATCH' }),
  rejectAppointment: (id) => request(`/appointments/${id}/reject`, { method: 'PATCH' }),
};
