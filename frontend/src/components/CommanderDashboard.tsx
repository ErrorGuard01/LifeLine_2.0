import React, { useState } from 'react';
import { Incident } from '../types';
import { Shield, Brain, Send, AlertCircle, CheckCircle2, MapPin } from 'lucide-react';
import { recommendDispatch, executeDispatch, fetchIncidentDetail } from '../lib/api';

interface CommanderProps {
  incidents: Incident[];
  onRefresh: () => void;
}

export const CommanderDashboard: React.FC<CommanderProps> = ({ incidents, onRefresh }) => {
  const [selectedIncident, setSelectedIncident] = useState<any>(null);
  const [isLoadingAI, setIsLoadingAI] = useState(false);
  const [dispatchStatus, setDispatchStatus] = useState<string | null>(null);

  const handleInspectAI = async (incidentId: number) => {
    setIsLoadingAI(true);
    try {
      const data = await fetchIncidentDetail(incidentId);
      setSelectedIncident(data);
    } catch {
      alert('Failed to load incident AI analysis.');
    } finally {
      setIsLoadingAI(false);
    }
  };

  const handleSafeDispatch = async (incidentId: number) => {
    setDispatchStatus(`Calculating safe route avoiding hazards...`);
    try {
      const rec = await recommendDispatch(incidentId);
      const mission = await executeDispatch(
        incidentId,
        rec.recommended_team?.id,
        rec.recommended_hospital?.id
      );
      setDispatchStatus(`Dispatched ${rec.recommended_team?.name}! ETA: ${mission.estimated_time_min} mins`);
      setTimeout(() => setDispatchStatus(null), 4000);
      onRefresh();
    } catch {
      setDispatchStatus('Dispatch execution failed.');
    }
  };

  const getPriorityBadge = (p: number) => {
    switch (p) {
      case 5: return 'bg-red-600 text-white';
      case 4: return 'bg-orange-600 text-white';
      case 3: return 'bg-yellow-600 text-white';
      case 2: return 'bg-blue-600 text-white';
      default: return 'bg-emerald-600 text-white';
    }
  };

  return (
    <div className="space-y-6">
      {dispatchStatus && (
        <div className="p-3 rounded-xl bg-sky-950 border border-sky-800 text-xs font-semibold text-sky-200">
          {dispatchStatus}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Incident Priority Queue (7 cols) */}
        <div className="lg:col-span-7 bg-slate-800/80 border border-slate-700 rounded-2xl p-5 shadow-xl space-y-4">
          <div className="flex items-center justify-between pb-3 border-b border-slate-700">
            <div>
              <h2 className="text-base font-bold text-white flex items-center">
                <Shield className="w-5 h-5 text-red-500 mr-2" />
                Verified Incidents Priority Queue
              </h2>
              <p className="text-xs text-slate-400">Section 3.2.4: Ordered Level 5 (Catastrophic) down to Level 1</p>
            </div>
            <button
              onClick={onRefresh}
              className="px-3 py-1 rounded-lg bg-slate-700 hover:bg-slate-600 text-xs font-semibold text-slate-200 transition"
            >
              Refresh
            </button>
          </div>

          <div className="space-y-3 max-h-[580px] overflow-y-auto pr-1">
            {incidents.map((inc) => (
              <div
                key={inc.id}
                className="bg-slate-900/90 border border-slate-700 rounded-xl p-4 hover:border-slate-600 transition"
              >
                <div className="flex items-start justify-between">
                  <span className={`px-2.5 py-0.5 rounded text-[10px] font-black uppercase tracking-wider ${getPriorityBadge(inc.priority_level)}`}>
                    Level {inc.priority_level} Priority
                  </span>
                  <span className="text-xs font-mono text-slate-400 capitalize">{inc.status}</span>
                </div>

                <h3 className="font-bold text-white text-sm mt-2">{inc.title}</h3>
                <p className="text-xs text-slate-400 mt-1 flex items-center">
                  <MapPin className="w-3.5 h-3.5 mr-1 text-red-400" />
                  {inc.address || `Coordinates (${inc.latitude.toFixed(4)}, ${inc.longitude.toFixed(4)})`}
                </p>

                <div className="grid grid-cols-3 gap-2 mt-3 py-1.5 px-2.5 rounded-lg bg-slate-950 border border-slate-800 text-[11px]">
                  <div>Victims: <span className="font-bold text-amber-300">{inc.total_victims}</span></div>
                  <div>Trapped: <span className="font-bold text-red-300">{inc.trapped_count}</span></div>
                  <div>Confidence: <span className="font-bold text-emerald-400">{(inc.confidence_score * 100).toFixed(0)}%</span></div>
                </div>

                <div className="flex space-x-2 mt-3 pt-2 border-t border-slate-800">
                  <button
                    onClick={() => handleInspectAI(inc.id)}
                    className="flex-1 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold transition flex items-center justify-center space-x-1"
                  >
                    <Brain className="w-3.5 h-3.5 text-purple-400" />
                    <span>AI Inspection</span>
                  </button>

                  {inc.status !== 'resolved' ? (
                    <button
                      onClick={() => handleSafeDispatch(inc.id)}
                      className="flex-1 py-1.5 rounded-lg bg-red-600 hover:bg-red-500 text-white text-xs font-bold transition flex items-center justify-center space-x-1"
                    >
                      <Send className="w-3.5 h-3.5" />
                      <span>Safe Dispatch</span>
                    </button>
                  ) : (
                    <span className="flex-1 text-center py-1.5 text-xs text-emerald-400 font-bold bg-emerald-950/40 rounded-lg">
                      Resolved
                    </span>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* AI Details Inspector (5 cols) */}
        <div className="lg:col-span-5 bg-slate-800/80 border border-slate-700 rounded-2xl p-5 shadow-xl flex flex-col">
          <div className="pb-3 border-b border-slate-700 mb-3">
            <h3 className="text-sm font-bold text-white flex items-center">
              <Brain className="w-4 h-4 text-purple-400 mr-2" />
              Multimodal AI Verification & Duplicate Inspector
            </h3>
            <p className="text-xs text-slate-400 mt-0.5">Click "AI Inspection" on any incident</p>
          </div>

          {selectedIncident ? (
            <div className="space-y-4 text-xs text-slate-300 overflow-y-auto">
              <div className="bg-slate-900 p-3.5 rounded-xl border border-slate-800 space-y-1.5">
                <div className="font-bold text-white text-sm">{selectedIncident.incident.title}</div>
                <div>Disaster: <strong className="capitalize text-amber-300">{selectedIncident.incident.disaster_type}</strong></div>
                <div>Priority: <strong className="text-red-400">Level {selectedIncident.incident.priority_level}</strong></div>
                <div>Multimodal Fused Confidence: <strong className="text-emerald-400">{(selectedIncident.incident.confidence_score * 100).toFixed(1)}%</strong></div>
              </div>

              {/* Duplicate Detection Equation 3.1 */}
              <div className="bg-slate-900 p-3.5 rounded-xl border border-slate-800 space-y-2">
                <div className="font-bold text-amber-400">Duplicate Resolution S = &alpha;T + &beta;I + &gamma;G</div>
                <p className="text-slate-400 text-[11px]">
                  Evaluates semantic text, YOLO visual fingerprint, and Haversine geo distance.
                </p>
                <div className="space-y-1.5 mt-2">
                  {selectedIncident.reports.map((r: any) => (
                    <div key={r.ticket_id} className="p-2 rounded bg-slate-950 border border-slate-800 flex justify-between items-center text-[11px]">
                      <div>
                        <span className="font-mono text-sky-400 font-bold">{r.ticket_id}</span>
                        <div className="text-slate-300 truncate max-w-[200px]">{r.description}</div>
                      </div>
                      <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${r.is_duplicate ? 'bg-amber-950 text-amber-400' : 'bg-emerald-950 text-emerald-400'}`}>
                        {r.is_duplicate ? `Duplicate (S=${r.duplicate_similarity_score})` : 'Primary'}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          ) : (
            <div className="flex-1 flex flex-col items-center justify-center text-center text-slate-500 py-16">
              <Brain className="w-10 h-10 text-slate-600 mb-2" />
              <span>Select an incident from the queue to inspect AI verification scores.</span>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
