'use client';

import React, { useState, useEffect } from 'react';
import { Role, Incident, DispatchMission, Hospital, VolunteerTask } from '../types';
import { Navbar } from '../components/Navbar';
import { CommanderDashboard } from '../components/CommanderDashboard';
import { CitizenReportForm } from '../components/CitizenReportForm';
import { RescuerMissionBoard } from '../components/RescuerMissionBoard';
import { HospitalDashboard } from '../components/HospitalDashboard';
import { VolunteerCoordination } from '../components/VolunteerCoordination';
import { EvaluationDashboard } from '../components/EvaluationDashboard';
import { fetchIncidents, fetchRescuerMissions, fetchHospitals, fetchVolunteerTasks } from '../lib/api';
import { getLocalReports } from '../lib/offline-store';

export default function Home() {
  const [currentRole, setCurrentRole] = useState<Role>('commander');
  const [isOffline, setIsOffline] = useState(false);
  const [cachedReports, setCachedReports] = useState<any[]>([]);

  // Application Data States
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [missions, setMissions] = useState<DispatchMission[]>([]);
  const [hospitals, setHospitals] = useState<Hospital[]>([]);
  const [tasks, setTasks] = useState<VolunteerTask[]>([]);

  const loadData = async () => {
    try {
      const [incRes, missRes, hospRes, taskRes] = await Promise.all([
        fetchIncidents(),
        fetchRescuerMissions(),
        fetchHospitals(),
        fetchVolunteerTasks(),
      ]);
      setIncidents(incRes || []);
      setMissions(missRes || []);
      setHospitals(hospRes || []);
      setTasks(taskRes || []);
    } catch (err) {
      console.warn('Network fetch error; running in offline or fallback mode');
    }
    setCachedReports(getLocalReports());
  };

  useEffect(() => {
    loadData();
    const interval = setInterval(loadData, 15000);
    return () => clearInterval(interval);
  }, []);

  const handleToggleOffline = () => {
    setIsOffline(!isOffline);
  };

  return (
    <div className="min-h-screen bg-slate-900 text-slate-100 flex flex-col font-sans">
      <Navbar
        currentRole={currentRole}
        onSelectRole={setCurrentRole}
        isOffline={isOffline}
        onToggleOffline={handleToggleOffline}
        cachedCount={cachedReports.length}
      />

      {/* Incident Command Alert Ribbon */}
      <div className="bg-gradient-to-r from-red-950/70 via-slate-900 to-orange-950/70 border-b border-red-900/30 px-4 py-2 text-xs">
        <div className="max-w-7xl mx-auto flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <span className="px-2 py-0.5 rounded bg-red-600 text-white font-bold uppercase tracking-wide text-[10px] animate-pulse">
              Live Alert
            </span>
            <span className="text-slate-300">
              Ghaziabad NCR Sector Active &bull; Hindon River Flood Warning &bull; Indirapuram Sector 62 Incident Managed
            </span>
          </div>
          <div className="hidden md:block text-slate-400 font-mono text-[11px]">
            GPS: 28.6692° N, 77.4538° E &bull; Multimodal AI Active
          </div>
        </div>
      </div>

      {/* Main Content Area */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6">
        {currentRole === 'commander' && (
          <CommanderDashboard incidents={incidents} onRefresh={loadData} />
        )}

        {currentRole === 'citizen' && (
          <CitizenReportForm
            isOffline={isOffline}
            cachedReports={cachedReports}
            onReportSubmitted={loadData}
          />
        )}

        {currentRole === 'rescuer' && (
          <RescuerMissionBoard missions={missions} onRefresh={loadData} />
        )}

        {currentRole === 'hospital' && (
          <HospitalDashboard hospitals={hospitals} onRefresh={loadData} />
        )}

        {currentRole === 'volunteer' && (
          <VolunteerCoordination tasks={tasks} onRefresh={loadData} />
        )}

        {currentRole === 'evaluation' && <EvaluationDashboard />}
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-800 py-4 bg-slate-950 text-xs text-slate-500 text-center">
        Life Line: Smart Disaster Response and Resource Allocation System &bull; B.Tech IT Project 2026 &bull; AKGEC, Ghaziabad
      </footer>
    </div>
  );
}
