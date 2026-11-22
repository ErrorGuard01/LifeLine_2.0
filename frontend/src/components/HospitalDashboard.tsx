import React, { useState, useEffect } from 'react';
import { Hospital } from '../types';
import { Building2, Bell, Bed, Activity, AlertOctagon } from 'lucide-react';
import { updateHospitalBeds, fetchIncomingPatients } from '../lib/api';

interface HospitalProps {
  hospitals: Hospital[];
  onRefresh: () => void;
}

export const HospitalDashboard: React.FC<HospitalProps> = ({ hospitals, onRefresh }) => {
  const [alerts, setAlerts] = useState<any[]>([]);

  useEffect(() => {
    async function loadAlerts() {
      try {
        const data = await fetchIncomingPatients(1);
        if (data.alerts) setAlerts(data.alerts);
      } catch {}
    }
    loadAlerts();
  }, []);

  const handleBedChange = async (hospId: number, currentBeds: number, delta: number) => {
    const updated = Math.max(0, currentBeds + delta);
    try {
      await updateHospitalBeds(hospId, updated);
      onRefresh();
    } catch {
      alert('Failed to update bed capacity.');
    }
  };

  return (
    <div className="space-y-6">
      {/* Advance Alerts Banner */}
      <div className="bg-slate-800/80 border border-slate-700 rounded-2xl p-5 shadow-xl space-y-3">
        <h3 className="text-sm font-bold text-white flex items-center">
          <Bell className="w-4 h-4 text-red-400 mr-2 animate-bounce" />
          Advance Notice of Incoming Emergency Patients (SDG 3 Triage Preparedness)
        </h3>
        {alerts.length > 0 ? (
          <div className="space-y-2">
            {alerts.map((a, idx) => (
              <div
                key={idx}
                className="p-3 rounded-xl bg-red-950/40 border border-red-800 text-xs flex justify-between items-center"
              >
                <div>
                  <strong className="text-red-300">{a.expected_victims} incoming patient(s)</strong> &bull; {a.incident_title}
                  <div className="text-slate-400 text-[11px]">Disaster: {a.disaster_type} &bull; Urgency: {(a.medical_urgency * 100).toFixed(0)}%</div>
                </div>
                <span className="px-2 py-1 rounded bg-red-600 text-white font-mono font-bold text-[10px]">
                  ETA {a.eta_minutes} mins
                </span>
              </div>
            ))}
          </div>
        ) : (
          <div className="text-xs text-slate-400">No emergency transfers currently en route.</div>
        )}
      </div>

      {/* Hospital Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-5">
        {hospitals.map((h) => (
          <div
            key={h.id}
            className="bg-slate-800/80 border border-slate-700 rounded-2xl p-5 shadow-xl flex flex-col justify-between"
          >
            <div>
              <div className="flex items-center justify-between mb-2">
                <span className="px-2 py-0.5 rounded bg-blue-950 text-blue-400 border border-blue-800 text-[10px] font-bold">
                  Trauma Level {h.trauma_level}
                </span>
                <span className="text-[10px] text-slate-400 font-mono capitalize">{h.status}</span>
              </div>

              <h4 className="font-bold text-white text-sm mt-1">{h.name}</h4>
              <p className="text-[11px] text-slate-400 mt-1">{h.address || 'Ghaziabad NCR'}</p>

              <div className="grid grid-cols-2 gap-2 mt-4 p-3 rounded-xl bg-slate-900 border border-slate-800 text-xs">
                <div>
                  <div className="text-slate-500 text-[10px]">Available Beds</div>
                  <div className="font-bold text-emerald-400 text-lg">{h.available_beds} / {h.total_beds}</div>
                </div>
                <div>
                  <div className="text-slate-500 text-[10px]">ICU Beds</div>
                  <div className="font-bold text-sky-400 text-lg">{h.icu_available} / {h.icu_total}</div>
                </div>
              </div>
            </div>

            <div className="mt-4 pt-3 border-t border-slate-700/80 flex space-x-2">
              <button
                onClick={() => handleBedChange(h.id, h.available_beds, -1)}
                className="flex-1 py-1.5 rounded-lg bg-slate-700 hover:bg-slate-600 text-slate-200 text-xs font-bold transition"
              >
                - Bed
              </button>
              <button
                onClick={() => handleBedChange(h.id, h.available_beds, 1)}
                className="flex-1 py-1.5 rounded-lg bg-slate-700 hover:bg-slate-600 text-slate-200 text-xs font-bold transition"
              >
                + Bed
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
