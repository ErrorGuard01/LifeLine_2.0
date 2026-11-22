import { Incident, Report, Hospital, RescueTeam, DispatchMission, VolunteerTask } from '../types';

const API_BASE = '/api';

export async function fetchAnalytics() {
  const res = await fetch(`${API_BASE}/analytics/summary`);
  return res.json();
}

export async function fetchIncidents(minPriority?: number): Promise<Incident[]> {
  const url = minPriority ? `${API_BASE}/incidents?min_priority=${minPriority}` : `${API_BASE}/incidents`;
  const res = await fetch(url);
  return res.json();
}

export async function fetchIncidentDetail(id: number) {
  const res = await fetch(`${API_BASE}/incidents/${id}`);
  return res.json();
}

export async function submitReport(data: any): Promise<Report> {
  const res = await fetch(`${API_BASE}/reports/json`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
  return res.json();
}

export async function trackReport(ticketId: string) {
  const res = await fetch(`${API_BASE}/reports/track/${ticketId}`);
  return res.json();
}

export async function syncOfflineReports(reports: any[]) {
  const res = await fetch(`${API_BASE}/reports/offline-sync`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ reports }),
  });
  return res.json();
}

export async function recommendDispatch(incidentId: number) {
  const res = await fetch(`${API_BASE}/dispatch/recommend`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ incident_id: incidentId }),
  });
  return res.json();
}

export async function executeDispatch(incidentId: number, teamId?: number, hospitalId?: number): Promise<DispatchMission> {
  const res = await fetch(`${API_BASE}/dispatch/execute`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      incident_id: incidentId,
      rescue_team_id: teamId,
      hospital_id: hospitalId,
    }),
  });
  return res.json();
}

export async function fetchRescuerMissions(): Promise<DispatchMission[]> {
  const res = await fetch(`${API_BASE}/rescuers/missions`);
  return res.json();
}

export async function updateMissionStatus(missionId: number, status: string) {
  const res = await fetch(`${API_BASE}/rescuers/missions/${missionId}/status`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ status }),
  });
  return res.json();
}

export async function fetchHospitals(): Promise<Hospital[]> {
  const res = await fetch(`${API_BASE}/hospitals`);
  return res.json();
}

export async function updateHospitalBeds(hospitalId: number, availableBeds: number) {
  const res = await fetch(`${API_BASE}/hospitals/${hospitalId}/capacity`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ available_beds: availableBeds }),
  });
  return res.json();
}

export async function fetchIncomingPatients(hospitalId: number) {
  const res = await fetch(`${API_BASE}/hospitals/${hospitalId}/incoming`);
  return res.json();
}

export async function fetchVolunteerTasks(): Promise<VolunteerTask[]> {
  const res = await fetch(`${API_BASE}/volunteers/tasks`);
  return res.json();
}

export async function joinVolunteerTask(taskId: number): Promise<VolunteerTask> {
  const res = await fetch(`${API_BASE}/volunteers/tasks/${taskId}/join`, {
    method: 'POST',
  });
  return res.json();
}

export async function fetchEvaluationMetrics() {
  const res = await fetch(`${API_BASE}/evaluation/metrics`);
  return res.json();
}
