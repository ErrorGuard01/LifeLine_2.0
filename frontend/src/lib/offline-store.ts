const STORAGE_KEY = 'lifeline_offline_reports';

export interface OfflineReportItem {
  ticket_id: string;
  description: string;
  latitude: number;
  longitude: number;
  victims_count: number;
  trapped_count: number;
  has_injuries: boolean;
  accessibility_status: string;
  channel: string;
  timestamp: string;
}

export function saveReportLocally(report: Omit<OfflineReportItem, 'timestamp'>): OfflineReportItem {
  const item: OfflineReportItem = {
    ...report,
    timestamp: new Date().toISOString(),
  };

  const existing = getLocalReports();
  existing.push(item);
  localStorage.setItem(STORAGE_KEY, JSON.stringify(existing));
  return item;
}

export function getLocalReports(): OfflineReportItem[] {
  if (typeof window === 'undefined') return [];
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? JSON.parse(raw) : [];
  } catch {
    return [];
  }
}

export function clearLocalReports(): void {
  if (typeof window !== 'undefined') {
    localStorage.removeItem(STORAGE_KEY);
  }
}

/** Formats an emergency report into a compact SMS string (Section 3.2.6) */
export function formatSMSFallback(report: {
  disaster_type?: string;
  latitude: number;
  longitude: number;
  victims_count: number;
  description: string;
}): string {
  const type = (report.disaster_type || 'EMERGENCY').toUpperCase();
  const lat = report.latitude.toFixed(4);
  const lng = report.longitude.toFixed(4);
  const victims = report.victims_count;
  const msg = report.description.slice(0, 80).replace(/#/g, '');
  return `LL#${type}#${lat}#${lng}#${victims}#${msg}`;
}
