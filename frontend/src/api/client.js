

const BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000/api";
const SAFE_BASE = BASE_URL.endsWith('/') ? BASE_URL.slice(0, -1) : BASE_URL;

async function request(path, options = {}) {
  const cleanPath = path.startsWith('/') ? path : `/${path}`;
  const url = `${SAFE_BASE}${cleanPath}`;

  const res = await fetch(url, {
    headers: { "Content-Type": "application/json", ...options.headers },
    ...options,
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `API error: ${res.status}`);
  }
  if (res.status === 204) return null;
  return res.json();
}

export const api = {
  getHealth: () => request("health"),
  
  // FIXED: Renamed this to toggleSimulation to match App.jsx
  toggleSimulation: () => request("toggle-sim"), 

  getSystemLogs: () => request("system/logs"),
  
  getIncidents: (params = {}) => {
    const q = new URLSearchParams(params).toString();
    return request(`incidents${q ? "?" + q : ""}`);
  },
  createIncident: (body) => request("incidents", { method: "POST", body: JSON.stringify(body) }),
  updateIncident: (id, body) => request(`incidents/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
  deleteIncident: (id) => request(`incidents/${id}`, { method: "DELETE" }),
  remediateIncident: (id, action) => request(`incidents/${id}/remediate`, {
    method: "POST",
    body: JSON.stringify({ action }),
  }),
  triggerRCA: (incident_id) => request("analysis/trigger", {
    method: "POST",
    body: JSON.stringify({ incident_id }),
  }),
  verifyAnalysis: (id) => request(`analysis/${id}/verify`, { method: "PATCH" }),
  getMetrics: (service) => request(service ? `metrics?service=${service}` : `metrics`),
};