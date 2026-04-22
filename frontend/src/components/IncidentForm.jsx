// import React, { useState } from 'react';
import { api } from '../api/client';

const IncidentForm = () => {
  const [title, setTitle] = useState('');
  const [service, setService] = useState('');
  const [logs, setLogs] = useState('');
  const [severity, setSeverity] = useState('MEDIUM'); // Default value

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    console.log("🚀 Sending Incident to Backend...");
    
    // Check min-length manually to avoid 422
    if (title.length < 5) {
      alert("Title must be at least 5 characters long!");
      return;
    }

    try {
      const data = {
        title: title,
        service: service,
        description: `Manual report for ${service}`, // Added to match schema
        error_logs: logs,
        severity: severity, // Now dynamically handled
        environment: "production", // Default required by schema
        auto_analyze: true 
      };

      const response = await api.createIncident(data);
      console.log("✅ Success! Backend Response:", response);
      alert("Incident Created Successfully!");
      
      // Clear form on success
      setTitle('');
      setService('');
      setLogs('');
    } catch (err) {
      console.error("❌ Submission Failed:", err.response?.data || err.message);
      alert(`Failed: ${err.response?.data?.detail?.[0]?.msg || "Check console for details"}`);
    }
  };

  return (
    <div className="p-6 max-w-md mx-auto bg-white rounded-xl shadow-md space-y-4 border border-purple-200">
      <h2 className="text-xl font-bold text-purple-700">Report New Incident</h2>
      <form onSubmit={handleSubmit} className="flex flex-col gap-4">
        
        <div className="flex flex-col gap-1">
          <label className="text-sm font-medium text-gray-700">Incident Title</label>
          <input 
            className="border p-2 rounded focus:ring-2 focus:ring-purple-500 outline-none"
            placeholder="Min 5 characters (e.g. Database Timeout)" 
            value={title}
            onChange={(e) => setTitle(e.target.value)} 
            required
          />
        </div>

        <div className="flex flex-col gap-1">
          <label className="text-sm font-medium text-gray-700">Service Name</label>
          <input 
            className="border p-2 rounded focus:ring-2 focus:ring-purple-500 outline-none"
            placeholder="e.g. auth-service" 
            value={service}
            onChange={(e) => setService(e.target.value)} 
            required
          />
        </div>

        <div className="flex flex-col gap-1">
          <label className="text-sm font-medium text-gray-700">Severity</label>
          <select 
            className="border p-2 rounded focus:ring-2 focus:ring-purple-500 outline-none"
            value={severity}
            onChange={(e) => setSeverity(e.target.value)}
          >
            <option value="LOW">Low</option>
            <option value="MEDIUM">Medium</option>
            <option value="HIGH">High</option>
            <option value="CRITICAL">Critical</option>
          </select>
        </div>

        <div className="flex flex-col gap-1">
          <label className="text-sm font-medium text-gray-700">Error Logs</label>
          <textarea 
            className="border p-2 rounded h-32 focus:ring-2 focus:ring-purple-500 outline-none"
            placeholder="Paste stack trace or logs here..." 
            value={logs}
            onChange={(e) => setLogs(e.target.value)}
            required
          ></textarea>
        </div>

        <button 
          type="submit" 
          className="bg-purple-600 text-white p-2 rounded font-bold hover:bg-purple-700 transition-all shadow-md active:scale-95"
        >
          Create & Analyze
        </button>
      </form>
    </div>
  );
};

export default IncidentForm;