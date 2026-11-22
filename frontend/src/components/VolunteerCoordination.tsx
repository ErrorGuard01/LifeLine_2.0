import React from 'react';
import { VolunteerTask } from '../types';
import { HeartHandshake, Users, CheckCircle } from 'lucide-react';
import { joinVolunteerTask } from '../lib/api';

interface VolunteerProps {
  tasks: VolunteerTask[];
  onRefresh: () => void;
}

export const VolunteerCoordination: React.FC<VolunteerProps> = ({ tasks, onRefresh }) => {
  const handleJoin = async (taskId: number) => {
    try {
      await joinVolunteerTask(taskId);
      alert('Successfully claimed volunteer assignment! Avoided duplicate relief deployment.');
      onRefresh();
    } catch {
      alert('Task full or error claiming assignment.');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3 bg-slate-800/80 border border-slate-700 rounded-2xl p-5 shadow-xl">
        <div>
          <h2 className="text-base font-bold text-white flex items-center">
            <HeartHandshake className="w-5 h-5 text-pink-400 mr-2" />
            Volunteer Relief Coordination Portal
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Section 4.2.6: Approved assignments so relief effort is systematically coordinated and not duplicated
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
        {tasks.map((t) => (
          <div
            key={t.id}
            className="bg-slate-800/80 border border-slate-700 rounded-2xl p-5 shadow-xl flex flex-col justify-between"
          >
            <div>
              <div className="flex items-center justify-between mb-2">
                <span className={`px-2 py-0.5 rounded text-[10px] font-bold capitalize ${
                  t.status === 'open' ? 'bg-emerald-950 text-emerald-400 border border-emerald-800' : 'bg-slate-700 text-slate-300'
                }`}>
                  {t.status}
                </span>
                <span className="text-xs font-mono text-pink-400 capitalize">{t.disaster_type}</span>
              </div>

              <h4 className="font-bold text-white text-sm mt-1">{t.title}</h4>
              <p className="text-xs text-slate-300 mt-2 line-clamp-3">{t.description}</p>

              <div className="mt-4 p-3 rounded-xl bg-slate-900 border border-slate-800 text-xs flex items-center justify-between">
                <span className="text-slate-400">Volunteers Assigned:</span>
                <span className="font-bold text-pink-400">{t.assigned_volunteers} / {t.required_volunteers}</span>
              </div>
            </div>

            <div className="mt-4 pt-3 border-t border-slate-700/80">
              {t.assigned_volunteers < t.required_volunteers ? (
                <button
                  onClick={() => handleJoin(t.id)}
                  className="w-full py-2 rounded-lg bg-pink-600 hover:bg-pink-500 text-xs font-bold text-white transition flex items-center justify-center space-x-1"
                >
                  <Users className="w-3.5 h-3.5" />
                  <span>Claim Assignment</span>
                </button>
              ) : (
                <div className="text-center py-2 text-xs text-slate-400 font-semibold bg-slate-900 rounded-lg flex items-center justify-center space-x-1">
                  <CheckCircle className="w-3.5 h-3.5 text-emerald-400" />
                  <span>Quota Complete</span>
                </div>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
