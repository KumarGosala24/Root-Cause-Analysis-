

import React from 'react';
import { Zap, CheckCircle, AlertTriangle, ShieldCheck, Brain, History, Edit3 } from 'lucide-react';

const RCAPanel = ({ analysis, incidentId, onRemediate, onVerify, theme, allIncidents, onEditLogs }) => {
  if (!analysis) return null;

  const getConfidenceColor = (score) => {
    if (score >= 0.8) return '#22c55e';
    if (score >= 0.5) return '#f59e0b';
    return '#ef4444';
  };

  const currentIncident = allIncidents?.find(i => i.id === incidentId);
  const similarIncidents = allIncidents?.filter(i => 
    i.id !== incidentId && 
    i.service === currentIncident?.service
  ).slice(0, 2);

  return (
    <div style={{ background: theme.isDark ? "#1e1b4b" : "#faf5ff", border: `1px solid ${theme.border}`, borderRadius: 12, overflow: "hidden", marginTop: 20 }}>
      {/* Header */}
      <div style={{ padding: "12px 16px", background: theme.isDark ? "#2e1065" : "#ede9fe", display: "flex", alignItems: "center", justifyContent: "space-between" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <Brain size={16} color="#7c3aed" />
          <span style={{ fontSize: 13, fontWeight: 700, color: theme.isDark ? "#ddd6fe" : "#4c1d95" }}>AI Root Cause Analysis</span>
          {analysis.is_human_verified && (
            <span style={{ fontSize: 10, background: "#16a34a", color: "#fff", padding: "2px 6px", borderRadius: 4, fontWeight: 700, display: "flex", alignItems: "center", gap: 3 }}>
              <CheckCircle size={10} /> VERIFIED
            </span>
          )}
        </div>
        <div style={{ fontSize: 10, color: theme.subtext }}>Kumar</div>
      </div>

      <div style={{ padding: 16, display: "flex", flexDirection: "column", gap: 14 }}>
        {/* Confidence Meter */}
        <div>
           <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
              <span style={{ fontSize: 11, fontWeight: 600 }}>Analysis Confidence</span>
              <span style={{ fontSize: 11, fontWeight: 700, color: getConfidenceColor(analysis.confidence_score) }}>{Math.round(analysis.confidence_score * 100)}%</span>
           </div>
           <div style={{ height: 6, background: theme.border, borderRadius: 3, overflow: 'hidden' }}>
              <div style={{ width: `${analysis.confidence_score * 100}%`, height: '100%', background: getConfidenceColor(analysis.confidence_score), transition: 'width 1s ease' }} />
           </div>
        </div>

        {/* LOG UPDATE BOX (The black box in your image) */}
        <div style={{ background: "#0f172a", padding: 12, borderRadius: 8, border: "1px solid #334155" }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
            <span style={{ fontSize: 10, color: '#64748b', fontWeight: 800 }}>RAW SYSTEM LOGS</span>
            <button 
              onClick={onEditLogs} 
              style={{ background: 'none', border: 'none', color: '#7c3aed', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 4, fontSize: 10, fontWeight: 700 }}
            >
              <Edit3 size={12} /> UPDATE LOGS
            </button>
          </div>
          <pre style={{ margin: 0, fontSize: 11, color: "#94a3b8", whiteSpace: "pre-wrap", fontFamily: 'monospace' }}>
            {currentIncident?.error_logs || "No logs available"}
          </pre>
        </div>

        {/* Root Cause Card */}
        <div style={{ background: theme.card, borderLeft: "4px solid #7c3aed", padding: 12, borderRadius: 8 }}>
          <div style={{ fontSize: 11, fontWeight: 700, color: "#7c3aed", marginBottom: 4 }}>DETAILED ROOT CAUSE</div>
          <p style={{ fontSize: 13, margin: 0, color: theme.text, lineHeight: 1.5 }}>{analysis.root_cause}</p>
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
          <div style={{ background: theme.card, borderLeft: "4px solid #dc2626", padding: 12, borderRadius: 8 }}>
             <div style={{ fontSize: 11, fontWeight: 700, color: "#ef4444", marginBottom: 8 }}>IMMEDIATE FIXES</div>
             {analysis.immediate_actions?.map((a, i) => (
               <div key={i} style={{ fontSize: 11, color: theme.text, marginBottom: 6, display: 'flex', justifyContent: 'space-between', alignItems: 'center', background: theme.bg, padding: '4px 8px', borderRadius: 4 }}>
                 <span>{a}</span>
                 <button onClick={() => onRemediate(incidentId, a)} style={{ background: 'none', border: 'none', cursor: 'pointer', color: '#7c3aed' }}><Zap size={12} fill="#7c3aed" /></button>
               </div>
             ))}
          </div>
          <div style={{ background: theme.card, borderLeft: "4px solid #16a34a", padding: 12, borderRadius: 8 }}>
             <div style={{ fontSize: 11, fontWeight: 700, color: "#22c55e", marginBottom: 6 }}>LONG-TERM FIXES</div>
             {analysis.long_term_fixes?.map((f, i) => <div key={i} style={{ fontSize: 11, color: theme.subtext, marginBottom: 4 }}>• {f}</div>)}
          </div>
        </div>

        {/* Similar History */}
        <div style={{ marginTop: 10, borderTop: `1px solid ${theme.border}`, paddingTop: 12 }}>
          <div style={{ fontSize: 10, fontWeight: 700, color: theme.subtext, marginBottom: 8, display: 'flex', alignItems: 'center', gap: 5 }}>
            <History size={12} /> HISTORICAL CONTEXT
          </div>
          {similarIncidents?.length > 0 ? similarIncidents.map(inc => (
            <div key={inc.id} style={{ fontSize: 10, padding: '6px', background: theme.bg, borderRadius: 4, marginBottom: 4, display: 'flex', justifyContent: 'space-between' }}>
              <span>{inc.title}</span>
              <span style={{ color: '#16a34a' }}>Resolved</span>
            </div>
          )) : <div style={{ fontSize: 10, color: theme.subtext }}>No previous matches.</div>}
        </div>

        {!analysis.is_human_verified && (
          <button 
            onClick={onVerify} 
            style={{ background: "#16a34a", color: "#fff", padding: "12px", border: "none", borderRadius: 8, cursor: "pointer", fontWeight: 700, fontSize: 14 }}
          >
            Verify Analysis
          </button>
        )}
      </div>
    </div>
  );
};

export default RCAPanel;