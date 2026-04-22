
import { useState, useEffect } from "react";
import {
  AlertTriangle, CheckCircle, Clock, Activity, Zap, Server, Plus, RefreshCw,
  Shield, AlertCircle, BarChart2, Brain, X, Loader2, Search,
  Download, Bell, Terminal, Moon, Sun, History, Edit3, Trash2
} from "lucide-react";

import { api } from "./api/client";
import RCAPanel from './components/RCAPanel';

// --- UI HELPERS ---
const Sparkline = ({ color }) => (
  <div style={{ display: 'flex', gap: 2, height: 15, marginTop: 10, alignItems: 'flex-end' }}>
    {[...Array(12)].map((_, i) => (
      <div key={i} style={{ flex: 1, height: `${Math.random() * 100}%`, background: color, opacity: 0.2 + (i * 0.05), borderRadius: 1 }} />
    ))}
  </div>
);

function ServiceMap({ incidents, theme }) {
  const services = [
    { id: 'auth', label: 'Auth Service', x: 50, y: 50 },
    { id: 'api', label: 'API Gateway', x: 250, y: 140 },
    { id: 'db', label: 'Primary DB', x: 450, y: 50 },
    { id: 'cache', label: 'Redis Cache', x: 450, y: 230 },
  ];
  const getStatus = (id) => incidents.find(i => i.service.toLowerCase().includes(id) && i.status !== 'resolved');
  return (
    <div style={{ background: theme.card, borderRadius: 15, padding: 20, border: `1px solid ${theme.border}`, marginBottom: 24 }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 20 }}>
        <Activity size={18} color="#7c3aed" />
        <span style={{ fontWeight: 700, fontSize: 14, color: theme.text }}>Impact Radius & Dependency Map</span>
      </div>
      <svg width="100%" height="280" viewBox="0 0 550 280" style={{ overflow: 'visible' }}>
        <line x1="170" y1="72" x2="250" y2="140" stroke={getStatus('auth') ? "#ef4444" : theme.border} strokeWidth={getStatus('auth') ? "3" : "2"} />
        <line x1="370" y1="140" x2="450" y2="72" stroke={getStatus('api') ? "#ef4444" : theme.border} strokeWidth={getStatus('api') ? "3" : "2"} />
        <line x1="370" y1="140" x2="450" y2="230" stroke={getStatus('api') ? "#ef4444" : theme.border} strokeWidth={getStatus('api') ? "3" : "2"} />
        {services.map(s => {
          const st = getStatus(s.id);
          const col = !st ? '#16a34a' : (st.severity === 'critical' ? '#dc2626' : '#ea580c');
          return (
            <g key={s.id}>
              <rect x={s.x} y={s.y} width="120" height="45" rx="8" fill={theme.isDark ? '#0f172a' : '#f8fafc'} stroke={col} strokeWidth="2" />
              <text x={s.x + 60} y={s.y + 28} textAnchor="middle" fill={theme.text} style={{ fontSize: 11, fontWeight: 700 }}>{s.label}</text>
              {st && <circle cx={s.x + 110} cy={s.y + 10} r="5" fill="#ef4444" style={{ animation: 'pulse 1.5s infinite' }} />}
            </g>
          );
        })}
      </svg>
    </div>
  );
}

export default function App() {
  const [incidents, setIncidents] = useState([]);
  const [liveLogs, setLiveLogs] = useState([]);
  const [selected, setSelected] = useState(null);
  const [isDark, setIsDark] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [currentTime, setCurrentTime] = useState(new Date());
  const [isSimActive, setIsSimActive] = useState(true);

  const theme = { isDark, bg: isDark ? "#0f172a" : "#f1f5f9", card: isDark ? "#1e293b" : "#ffffff", text: isDark ? "#f1f5f9" : "#111827", subtext: isDark ? "#94a3b8" : "#64748b", border: isDark ? "#334155" : "#e5e7eb", nav: isDark ? "#020617" : "#1e1b4b" };

  const refreshData = async () => {
    try { 
      const data = await api.getIncidents(); 
      setIncidents(data); 
      if (selected) {
        const updated = data.find(i => i.id === selected.id);
        if (updated) setSelected(updated);
      }
    } catch (e) { console.error(e); }
  };

  // src/App.jsx
useEffect(() => { 
  refreshData();

  const logInterval = setInterval(async () => {
    try { 
      // Fetch the logs from the backend
      const logs = await api.getSystemLogs(); 
      
      // If logs come back (Simulation is active), add them to the terminal
      if (logs && logs.length > 0) {
        setLiveLogs(prev => [...logs, ...prev].slice(0, 25)); 
      }
    } catch(e) { 
      console.error("Log fetch failed - check if backend is running"); 
    }
  }, 3000);

  const clockInterval = setInterval(() => setCurrentTime(new Date()), 1000);
  
  return () => { 
    clearInterval(logInterval); 
    clearInterval(clockInterval); 
  };
}, [selected?.id]);

  // Inside App.jsx
const toggleSimulation = async () => {
  try {
    // Call the fixed API client method
    const res = await api.toggleSimulation();
    
    // Update the UI state with the value returned from FastAPI
    setIsSimActive(res.active);
  } catch (e) {
    console.error("Simulation toggle failed:", e);
    alert("System Communication Error: Could not toggle simulation.");
  }
};

  const handleCreate = async (formData) => {
    try {
      const newInc = await api.createIncident(formData);
      setIncidents(prev => [newInc, ...prev]);
      setShowCreate(false);
      if (formData.auto_analyze) {
        await api.triggerRCA(newInc.id);
        await refreshData();
      }
    } catch (err) { alert("Failed to create: " + err.message); }
  };

  const handleVerify = async (analysisId) => {
    try {
      await api.verifyAnalysis(analysisId);
      const inc = incidents.find(i => i.analyses && i.analyses[0]?.id === analysisId);
      if (inc) await api.updateIncident(inc.id, { status: "resolved" });
      await refreshData();
    } catch (err) { console.error(err); }
  };

  const handleRemediate = async (id, action) => {
    try {
      await api.remediateIncident(id, action);
      await api.updateIncident(id, { status: "resolved" });
      await refreshData();
    } catch (e) { alert("Remediation failed"); }
  };

  const handleUpdateLogs = async (id, currentLogs) => {
    const newLogs = window.prompt("Update System Logs:", currentLogs);
    if (newLogs !== null) {
      try { await api.updateIncident(id, { error_logs: newLogs }); await refreshData(); } catch (err) { alert("Failed to update logs"); }
    }
  };

  const handleDelete = async (id) => {
    if (window.confirm("Delete incident?")) {
      try { await api.deleteIncident(id); setIncidents(prev => prev.filter(inc => inc.id !== id)); setSelected(null); } catch (err) { alert("Delete failed"); }
    }
  };

  const getSLA = (createdAt) => {
    const diff = Math.floor((currentTime - new Date(createdAt)) / 1000);
    const rem = Math.max(0, 1800 - diff);
    return { text: `${Math.floor(rem / 60)}m ${rem % 60}s`, isCritical: rem < 300 };
  };

  return (
    <div style={{ minHeight: "100vh", background: theme.bg, color: theme.text }}>
      <style>{`@keyframes pulse { 0% { opacity: 1; } 50% { opacity: 0.3; } 100% { opacity: 1; } }`}</style>
      
      {/* Nav */}
      <div style={{ background: theme.nav, padding: "12px 24px", display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        {/* Navbar */}
<div style={{ 
  background: theme.nav, 
  padding: "12px 24px", 
  display: "flex", 
  justifyContent: "space-between", 
  alignItems: "center",
  transition: "all 0.3s ease" // Makes the theme switch feel smooth
}}>
  <div style={{ 
    display: "flex", 
    alignItems: "center", 
    gap: 10,
    color: "#ffffff" // PRO TIP: Keep this white if the nav background is always dark
  }}>
    <Brain color="#7c3aed" /> 
    <strong style={{ color: "#ffffff" }}>RCA COMMAND CENTER</strong> 
  </div>
  
  {/* Rest of the nav buttons... */}
</div>
        <div style={{ display: "flex", gap: 12 }}>
          <button onClick={() => setIsDark(!isDark)} style={{ background: "none", border: "none", color: "#fff", cursor: 'pointer' }}>{isDark ? <Sun size={18} /> : <Moon size={18} />}</button>
          <button onClick={() => setShowCreate(true)} style={{ background: "#7c3aed", border: "none", color: "#fff", padding: "6px 16px", borderRadius: 6, fontWeight: "bold", cursor: 'pointer' }}>+ NEW INCIDENT</button>
        </div>
      </div>

      <div style={{ maxWidth: 1200, margin: "24px auto", padding: "0 20px" }}>
        {/* Stats */}
        <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 16, marginBottom: 24 }}>
          {[{l: 'Total Incidents', v: incidents.length, c: '#7c3aed'}, {l: 'Active Issues', v: incidents.filter(i=>i.status!=='resolved').length, c: '#dc2626'}, {l: 'Auto-Healed', v: incidents.filter(i=>i.status==='resolved').length, c: '#16a34a'}, {l: 'AI Reports', v: incidents.filter(i=>i.analyses?.length>0).length, c: '#ea580c'}].map((s,i)=>(
            <div key={i} style={{ background: theme.card, padding: 20, borderRadius: 12, border: `1px solid ${theme.border}` }}>
              <div style={{ fontSize: 12, color: theme.subtext, fontWeight: 600 }}>{s.l}</div>
              <div style={{ fontSize: 28, fontWeight: 800 }}>{s.v}</div>
              <Sparkline color={s.c} />
            </div>
          ))}
        </div>

        <ServiceMap incidents={incidents} theme={theme} />

        {/* Live Terminal with Simulation Control */}
        <div style={{ background: '#020617', borderRadius: 12, padding: 20, border: '1px solid #1e293b', marginBottom: 24 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
            <div style={{ color: isSimActive ? '#22c55e' : '#64748b', fontSize: 12, fontWeight: 700, display: 'flex', alignItems: 'center', gap: 8 }}>
              <Terminal size={14} /> {isSimActive ? "LIVE SYSTEM LOGS (ACTIVE)" : "SYSTEM LOGS (PAUSED)"}
            </div>
            <button onClick={toggleSimulation} style={{ background: isSimActive ? 'rgba(239, 68, 68, 0.1)' : 'rgba(34, 197, 94, 0.1)', border: `1px solid ${isSimActive ? '#ef4444' : '#22c55e'}`, color: isSimActive ? '#ef4444' : '#22c55e', padding: '4px 10px', borderRadius: 6, fontSize: 10, fontWeight: 700, cursor: 'pointer' }}>
              {isSimActive ? "STOP SIMULATION" : "START SIMULATION"}
            </button>
          </div>
          <div style={{ height: 100, overflowY: 'hidden', display: 'flex', flexDirection: 'column-reverse', gap: 4, fontFamily: 'monospace', fontSize: 11 }}>
            {liveLogs.map((l, i) => <div key={i} style={{ color: isSimActive ? '#94a3b8' : '#334155' }}><span style={{ color: isSimActive ? '#6366f1' : '#334155' }}>▶</span> {l}</div>)}
          </div>
        </div>

        {/* Incident List */}
        <div style={{ display: "grid", gap: 10 }}>
          {incidents.map(inc => (
            <div key={inc.id} onClick={() => setSelected(inc)} style={{ background: theme.card, padding: 16, borderRadius: 10, border: `1px solid ${theme.border}`, cursor: 'pointer' }}>
               <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontWeight: 700 }}>{inc.title}</span>
                <span style={{ fontSize: 10, padding: '4px 8px', borderRadius: 4, background: inc.status === 'resolved' ? '#16a34a' : '#1d4ed8', color: '#fff' }}>{inc.status}</span>
               </div>
            </div>
          ))}
        </div>
      </div>

      {/* Side Panel */}
      {selected && (
        <div style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,0.7)", display: "flex", justifyContent: "flex-end", zIndex: 100 }}>
          <div style={{ width: 600, background: theme.card, height: "100%", padding: 30, overflowY: "auto", borderLeft: `4px solid #7c3aed` }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 }}>
              <h2 style={{ margin: 0 }}>{selected.title}</h2>
              <div style={{ display: 'flex', gap: 12 }}>
                {(selected.analyses?.[0]?.is_human_verified || selected.status === 'resolved') && (
                  <button onClick={() => handleDelete(selected.id)} style={{ background: 'none', border: 'none', color: '#ef4444', cursor: 'pointer' }}><Trash2 size={20} /></button>
                )}
                <button onClick={() => setSelected(null)} style={{ background: 'none', border: 'none', color: theme.text, cursor: 'pointer' }}><X size={24} /></button>
              </div>
            </div>
            
            {selected.status !== 'resolved' && (
              <div style={{ marginBottom: 20, padding: 10, background: getSLA(selected.created_at).isCritical ? '#fef2f2' : '#f0f9ff', border: `1px solid ${getSLA(selected.created_at).isCritical ? '#fee2e2' : '#e0f2fe'}`, borderRadius: 8, color: getSLA(selected.created_at).isCritical ? '#dc2626' : '#0369a1', fontSize: 12, fontWeight: 700, display: 'flex', alignItems: 'center', gap: 8 }}>
                <Clock size={16} /> SLA REMAINING: {getSLA(selected.created_at).text}
              </div>
            )}

            {selected.analyses?.length > 0 ? (
              <RCAPanel 
                analysis={selected.analyses[0]} 
                incidentId={selected.id} 
                onRemediate={handleRemediate} 
                onVerify={() => handleVerify(selected.analyses[0].id)} 
                onEditLogs={() => handleUpdateLogs(selected.id, selected.error_logs)}
                theme={theme} 
                allIncidents={incidents} 
              />
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 15 }}>
                <div style={{ background: "#0f172a", padding: 15, borderRadius: 8, fontSize: 12, color: '#94a3b8', fontFamily: 'monospace' }}>{selected.error_logs}</div>
                <button onClick={async () => { await api.triggerRCA(selected.id); refreshData(); }} style={{ width: '100%', padding: 15, background: '#7c3aed', color: '#fff', border: 'none', borderRadius: 8, fontWeight: 700 }}>Run AI RCA Analysis</button>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Create Modal */}
      {showCreate && (
        <div style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,0.8)", display: "flex", alignItems: "center", justifyContent: "center", zIndex: 110 }}>
          <div style={{ background: theme.card, padding: 30, borderRadius: 12, width: 450, border: `1px solid ${theme.border}` }}>
            <h3 style={{ marginTop: 0 }}>Report New Incident</h3>
            <form onSubmit={(e) => {
              e.preventDefault();
              const d = new FormData(e.target);
              handleCreate({ title: d.get("title"), service: d.get("service"), error_logs: d.get("error_logs"), severity: d.get("severity"), auto_analyze: true });
            }}>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                <input name="title" placeholder="Incident Title" required style={{ width: '100%', padding: 10, background: theme.bg, border: `1px solid ${theme.border}`, color: theme.text, borderRadius: 6 }} />
                <input name="service" placeholder="Service Name" required style={{ width: '100%', padding: 10, background: theme.bg, border: `1px solid ${theme.border}`, color: theme.text, borderRadius: 6 }} />
                <select name="severity" style={{ width: '100%', padding: 10, background: theme.bg, border: `1px solid ${theme.border}`, color: theme.text, borderRadius: 6 }}>
                  <option value="critical">Critical</option><option value="high">High</option><option value="medium">Medium</option><option value="low">Low</option>
                </select>
                <textarea name="error_logs" placeholder="Paste Error Logs..." style={{ width: '100%', height: 100, padding: 10, background: theme.bg, border: `1px solid ${theme.border}`, color: theme.text, borderRadius: 6 }} />
                <button type="submit" style={{ width: '100%', padding: 12, background: '#7c3aed', color: '#fff', border: 'none', borderRadius: 8, fontWeight: 700 }}>Create & Analyze</button>
                <button type="button" onClick={() => setShowCreate(false)} style={{ width: '100%', background: 'none', border: 'none', color: theme.subtext }}>Cancel</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}