import React from 'react';
import { DispatchMission } from '../types';
import { Truck, CheckCircle2, Clock, Navigation, MapPin } from 'lucide-react';
import { updateMissionStatus } from '../lib/api';

interface RescuerProps {
  missions: DispatchMission[];
  onRefresh: () => void;
}

export const RescuerMissionBoard: React.FC<RescuerProps> = ({ missions, onRefresh }) => {
  const handleUpdate = async (missionId: number, status: string) => {
    try {
      await updateMissionStatus(missionId, status);
      if (status === 'completed') {
        alert('Mission marked completed! Rescue team immediately reallocated to available status.');
      }
      onRefresh();
    } catch {
      alert('Failed to update mission status.');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3 bg-slate-800/80 border border-slate-700 rounded-2xl p-5 shadow-xl">
        <div>
          <h2 className="text-base font-bold text-white flex items-center">
            <Truck className="w-5 h-5 text-sky-400 mr-2" />
            Rescuer Priority Mission Board
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Missions ranked by five-level priority &bull; Automatic safe route navigation &bull; Immediate reallocation
          </p>
        </div>
        <button
          onClick={onRefresh}
          className="px-3 py-1.5 rounded-lg bg-slate-700 hover:bg-slate-600 text-xs font-semibold text-slate-200 transition"
        >
          Refresh Missions
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
        {missions.map((m) => (
          <div
            key={m.id}
            className="bg-slate-800/80 border border-slate-700 rounded-2xl p-5 shadow-xl flex flex-col justify-between"
          >
            <div>
              <div className="flex items-center justify-between mb-2">
                <span className={`px-2.5 py-0.5 rounded text-[10px] font-black uppercase text-white ${
                  (m.incident?.priority_level || 3) >= 4 ? 'bg-red-600' : 'bg-yellow-600'
                }`}>
                  Level {m.incident?.priority_level || 3} Priority
                </span>
                <span className="text-xs font-mono font-bold uppercase text-sky-400">{m.status}</span>
              </div>

              <h3 className="font-bold text-white text-sm mt-1">{m.incident?.title || 'Emergency Mission'}</h3>
              <p className="text-xs text-slate-400 mt-1 flex items-center">
                <MapPin className="w-3.5 h-3.5 mr-1 text-red-400" />
                {m.incident?.address || 'Target Location'}
              </p>

              <div className="mt-3 p-3 rounded-xl bg-slate-900 border border-slate-800 text-xs space-y-1.5">
                <div className="flex justify-between">
                  <span className="text-slate-400">Route Distance:</span>
                  <span className="font-bold text-slate-200">{m.distance_km} km</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Estimated Arrival:</span>
                  <span className="font-bold text-sky-300">{m.estimated_time_min} mins</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Assigned Team:</span>
                  <span className="font-bold text-emerald-400">{m.rescue_team?.name || 'NDRF Unit'}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Destination Hospital:</span>
                  <span className="font-bold text-indigo-400">{m.hospital?.name || 'District MMG'}</span>
                </div>
              </div>
            </div>

            <div className="mt-4 pt-3 border-t border-slate-700/80 flex space-x-2">
              {m.status === 'dispatched' ? (
                <button
                  onClick={() => handleUpdate(m.id, 'en_route')}
                  className="flex-1 py-2 rounded-lg bg-sky-600 hover:bg-sky-500 text-xs font-bold text-white transition flex items-center justify-center space-x-1"
                >
                  <Navigation className="w-3.5 h-3.5" />
                  <span>Start En Route</span>
                </button>
              ) : m.status === 'en_route' ? (
                <button
                  onClick={() => handleUpdate(m.id, 'on_scene')}
                  className="flex-1 py-2 rounded-lg bg-amber-600 hover:bg-amber-500 text-xs font-bold text-white transition flex items-center justify-center space-x-1"
                >
                  <Clock className="w-3.5 h-3.5" />
                  <span>Mark On Scene</span>
                </button>
              ) : m.status === 'on_scene' ? (
                <button
                  onClick={() => handleUpdate(m.id, 'completed')}
                  className="flex-1 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-bold text-white transition flex items-center justify-center space-x-1"
                >
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  <span>Complete Mission</span>
                </button>
              ) : (
                <div className="w-full text-center py-2 text-xs text-emerald-400 font-bold bg-emerald-950/40 rounded-lg">
                  Mission Accomplished
                </div>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
