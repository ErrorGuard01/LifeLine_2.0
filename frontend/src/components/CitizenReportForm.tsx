import React, { useState } from 'react';
import { Camera, Mic, MapPin, Send, AlertTriangle, HardDrive, MessageSquare, Search } from 'lucide-react';
import { submitReport, trackReport, syncOfflineReports } from '../lib/api';
import { saveReportLocally, formatSMSFallback, clearLocalReports } from '../lib/offline-store';

interface CitizenProps {
  isOffline: boolean;
  cachedReports: any[];
  onReportSubmitted: () => void;
}

export const CitizenReportForm: React.FC<CitizenProps> = ({ isOffline, cachedReports, onReportSubmitted }) => {
  const [description, setDescription] = useState('');
  const [lat, setLat] = useState('28.6692');
  const [lng, setLng] = useState('77.4538');
  const [victims, setVictims] = useState(1);
  const [trapped, setTrapped] = useState(0);
  const [hasInjuries, setHasInjuries] = useState(false);
  const [accessibility, setAccessibility] = useState('open');
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Tracking
  const [searchTicket, setSearchTicket] = useState('');
  const [trackingData, setTrackingData] = useState<any>(null);
  const [isTracking, setIsTracking] = useState(false);

  // Voice recording mock
  const [isRecording, setIsRecording] = useState(false);
  const [audioLabel, setAudioLabel] = useState('Record Voice');

  const handleVoiceRecord = () => {
    if (!isRecording) {
      setIsRecording(true);
      setAudioLabel('Listening...');
      setTimeout(() => {
        setIsRecording(false);
        setAudioLabel('Audio Captured');
        setDescription((prev) => (prev ? prev + ' ' : '') + '[Audio Transcript: Rising water, road flooded, need boat rescue]');
      }, 2500);
    }
  };

  const loadScenario = (type: 'flood' | 'fire' | 'collapse') => {
    if (type === 'flood') {
      setDescription('Hindon river has overflowed into the residential colony, water is chest-high and 4 people are stranded on the rooftop!');
      setVictims(4);
      setTrapped(4);
      setAccessibility('cut_off');
    } else if (type === 'fire') {
      setDescription('Massive blaze in chemical manufacturing unit, thick black toxic smoke billowing and spreading to adjacent homes.');
      setVictims(3);
      setTrapped(1);
      setHasInjuries(true);
      setAccessibility('partially_blocked');
    } else if (type === 'collapse') {
      setDescription('Multi-story commercial structure collapsed suddenly following tremor, multiple screams heard from under the rubble slabs.');
      setVictims(10);
      setTrapped(6);
      setHasInjuries(true);
      setAccessibility('partially_blocked');
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!description.trim()) return;

    setIsSubmitting(true);
    const ticketId = 'LL-' + Math.random().toString(36).substr(2, 6).toUpperCase();

    const reportPayload = {
      description,
      latitude: parseFloat(lat) || 28.6692,
      longitude: parseFloat(lng) || 77.4538,
      victims_count: victims,
      trapped_count: trapped,
      has_injuries: hasInjuries,
      accessibility_status: accessibility,
      channel: isOffline ? 'offline_sync' : 'web',
      ticket_id: ticketId,
    };

    if (isOffline) {
      saveReportLocally(reportPayload);
      alert(`Report saved to browser local storage (Offline Mode)! Ticket ID: ${ticketId}`);
      setDescription('');
      setIsSubmitting(false);
      onReportSubmitted();
      return;
    }

    try {
      const res = await submitReport(reportPayload);
      alert(`Emergency report transmitted! Ticket ID: ${res.ticket_id}`);
      setDescription('');
      setSearchTicket(res.ticket_id);
      onReportSubmitted();
    } catch {
      saveReportLocally(reportPayload);
      alert(`Network disconnected. Saved report locally with Ticket: ${ticketId}`);
      onReportSubmitted();
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleTrack = async () => {
    if (!searchTicket.trim()) return;
    setIsTracking(true);
    try {
      const res = await trackReport(searchTicket.trim());
      setTrackingData(res);
    } catch {
      setTrackingData({ error: 'Ticket not found or awaiting upload sync.' });
    } finally {
      setIsTracking(false);
    }
  };

  const handleSyncAll = async () => {
    if (cachedReports.length === 0) return;
    try {
      await syncOfflineReports(cachedReports);
      clearLocalReports();
      alert(`Successfully synchronized ${cachedReports.length} offline reports with central server!`);
      onReportSubmitted();
    } catch {
      alert('Sync failed: server is unreachable.');
    }
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
      {/* Emergency Form (7 cols) */}
      <div className="lg:col-span-7 bg-slate-800/80 border border-slate-700 rounded-2xl p-6 shadow-xl space-y-5">
        <div className="flex items-center justify-between pb-3 border-b border-slate-700">
          <div>
            <h2 className="text-base font-bold text-white flex items-center">
              <AlertTriangle className="w-5 h-5 text-red-500 mr-2" />
              Citizen Emergency Reporting Portal
            </h2>
            <p className="text-xs text-slate-400 mt-0.5">
              Multimodal verification: Text NLP, Whisper audio & YOLO visual damage validation
            </p>
          </div>
          {isOffline && (
            <span className="px-2.5 py-1 rounded bg-amber-950 text-amber-400 border border-amber-800 text-xs font-semibold">
              Offline Active
            </span>
          )}
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider mb-1">
              Description of Emergency *
            </label>
            <textarea
              rows={3}
              required
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Describe what happened, hazard type, trapped people, landmarks..."
              className="w-full bg-slate-900 border border-slate-700 rounded-xl px-3.5 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:border-red-500"
            />
          </div>

          {/* Quick presets */}
          <div className="flex items-center space-x-2 text-xs text-slate-400">
            <span>Quick Scenarios:</span>
            <button type="button" onClick={() => loadScenario('flood')} className="text-sky-400 hover:underline">Flood</button>
            <span>&bull;</span>
            <button type="button" onClick={() => loadScenario('fire')} className="text-red-400 hover:underline">Fire</button>
            <span>&bull;</span>
            <button type="button" onClick={() => loadScenario('collapse')} className="text-amber-400 hover:underline">Building Collapse</button>
          </div>

          {/* Multimodal Inputs */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="border border-dashed border-slate-700 rounded-xl p-3 bg-slate-900/50">
              <div className="flex items-center justify-between text-xs font-semibold text-slate-300 mb-1">
                <span className="flex items-center"><Camera className="w-3.5 h-3.5 mr-1 text-sky-400" /> Photo Upload</span>
                <span className="text-[10px] text-slate-500">YOLO Validation</span>
              </div>
              <input type="file" accept="image/*" className="w-full text-xs text-slate-400 file:mr-2 file:py-1 file:px-2 file:rounded file:bg-slate-800 file:border-0 file:text-slate-300" />
            </div>

            <div className="border border-dashed border-slate-700 rounded-xl p-3 bg-slate-900/50">
              <div className="flex items-center justify-between text-xs font-semibold text-slate-300 mb-1">
                <span className="flex items-center"><Mic className="w-3.5 h-3.5 mr-1 text-red-400" /> Speech Audio</span>
                <span className="text-[10px] text-slate-500">Whisper STT</span>
              </div>
              <button
                type="button"
                onClick={handleVoiceRecord}
                className={`mt-1 px-3 py-1.5 rounded-lg text-xs font-medium border flex items-center space-x-1.5 transition ${
                  isRecording ? 'bg-red-800 text-red-100 border-red-700' : 'bg-slate-800 hover:bg-slate-700 text-slate-200 border-slate-700'
                }`}
              >
                <span className={`w-2 h-2 rounded-full ${isRecording ? 'bg-red-400 animate-ping' : 'bg-red-500'}`} />
                <span>{audioLabel}</span>
              </button>
            </div>
          </div>

          {/* Victims & Urgency */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
            <div>
              <label className="block text-slate-400 mb-1">Victims Count</label>
              <input
                type="number"
                min="0"
                value={victims}
                onChange={(e) => setVictims(parseInt(e.target.value) || 0)}
                className="w-full bg-slate-900 border border-slate-700 rounded-lg px-2.5 py-1.5 text-slate-100"
              />
            </div>
            <div>
              <label className="block text-slate-400 mb-1">Trapped Count</label>
              <input
                type="number"
                min="0"
                value={trapped}
                onChange={(e) => setTrapped(parseInt(e.target.value) || 0)}
                className="w-full bg-slate-900 border border-slate-700 rounded-lg px-2.5 py-1.5 text-slate-100"
              />
            </div>
            <div>
              <label className="block text-slate-400 mb-1">Accessibility</label>
              <select
                value={accessibility}
                onChange={(e) => setAccessibility(e.target.value)}
                className="w-full bg-slate-900 border border-slate-700 rounded-lg px-2 py-1.5 text-slate-100"
              >
                <option value="open">Road Open</option>
                <option value="partially_blocked">Partially Blocked</option>
                <option value="cut_off">Cut Off</option>
              </select>
            </div>
            <div className="flex items-center pt-4">
              <label className="flex items-center space-x-1.5 text-xs font-semibold text-red-400 cursor-pointer">
                <input
                  type="checkbox"
                  checked={hasInjuries}
                  onChange={(e) => setHasInjuries(e.target.checked)}
                  className="rounded bg-slate-900 border-slate-700 text-red-600"
                />
                <span>Injured Casualties</span>
              </label>
            </div>
          </div>

          {/* GPS Coordinates */}
          <div className="grid grid-cols-2 gap-3 text-xs">
            <div>
              <label className="block text-slate-400 mb-1">Latitude</label>
              <input
                type="text"
                value={lat}
                onChange={(e) => setLat(e.target.value)}
                className="w-full bg-slate-900 border border-slate-700 rounded-lg px-2.5 py-1.5 text-slate-100 font-mono"
              />
            </div>
            <div>
              <label className="block text-slate-400 mb-1">Longitude</label>
              <input
                type="text"
                value={lng}
                onChange={(e) => setLng(e.target.value)}
                className="w-full bg-slate-900 border border-slate-700 rounded-lg px-2.5 py-1.5 text-slate-100 font-mono"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={isSubmitting}
            className="w-full py-3 px-4 rounded-xl bg-gradient-to-r from-red-600 to-orange-600 hover:from-red-500 hover:to-orange-500 text-white font-bold text-sm shadow-lg shadow-red-600/30 transition flex items-center justify-center space-x-2"
          >
            <Send className="w-4 h-4" />
            <span>{isSubmitting ? 'Transmitting...' : 'Submit Emergency Report'}</span>
          </button>
        </form>
      </div>

      {/* Right Column: Tracking & Offline/SMS (5 cols) */}
      <div className="lg:col-span-5 space-y-6">
        
        {/* Ticket Tracking */}
        <div className="bg-slate-800/80 border border-slate-700 rounded-2xl p-5 shadow-xl">
          <h3 className="text-sm font-bold text-white flex items-center mb-2">
            <Search className="w-4 h-4 text-sky-400 mr-2" />
            Live Incident Status Tracking
          </h3>
          <p className="text-xs text-slate-400 mb-3">Lookup dispatched rescuers and hospital triage.</p>
          <div className="flex space-x-2">
            <input
              type="text"
              placeholder="e.g. LL-8910A"
              value={searchTicket}
              onChange={(e) => setSearchTicket(e.target.value.toUpperCase())}
              className="flex-1 bg-slate-900 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-slate-100 font-mono"
            />
            <button
              type="button"
              onClick={handleTrack}
              disabled={isTracking}
              className="px-4 py-1.5 rounded-lg bg-sky-600 hover:bg-sky-500 text-xs font-bold text-white transition"
            >
              {isTracking ? 'Searching...' : 'Track'}
            </button>
          </div>

          {trackingData && (
            <div className="mt-3 p-3 rounded-xl bg-slate-900 border border-slate-800 text-xs text-slate-300 space-y-1">
              {trackingData.error ? (
                <div className="text-red-400">{trackingData.error}</div>
              ) : (
                <>
                  <div className="flex justify-between font-bold">
                    <span>Ticket: {trackingData.ticket_id}</span>
                    <span className="text-emerald-400 uppercase">{trackingData.status}</span>
                  </div>
                  <div>Disaster: <strong className="capitalize text-amber-300">{trackingData.disaster_type}</strong></div>
                  {trackingData.incident && (
                    <div>Priority: <strong className="text-red-400">Level {trackingData.incident.priority_level}</strong></div>
                  )}
                  {trackingData.mission && (
                    <div className="pt-1 mt-1 border-t border-slate-800 text-sky-300">
                      <div>Assigned Unit: <strong>{trackingData.mission.team_name}</strong></div>
                      <div>ETA: <strong>{trackingData.mission.estimated_arrival_min} mins</strong></div>
                    </div>
                  )}
                </>
              )}
            </div>
          )}
        </div>

        {/* Offline Cache & Batch Sync */}
        <div className="bg-slate-800/80 border border-slate-700 rounded-2xl p-5 shadow-xl">
          <div className="flex items-center justify-between mb-2">
            <h3 className="text-sm font-bold text-white flex items-center">
              <HardDrive className="w-4 h-4 text-amber-400 mr-2" />
              Local Storage Cache
            </h3>
            <span className="text-xs font-mono px-2 py-0.5 rounded bg-slate-700 text-slate-300">
              {cachedReports.length} pending
            </span>
          </div>
          <p className="text-xs text-slate-400 mb-3">
            Offline-first architecture stores emergency reports locally and auto-synchronizes when online.
          </p>
          <button
            type="button"
            onClick={handleSyncAll}
            disabled={cachedReports.length === 0}
            className="w-full py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-xs font-bold text-white transition"
          >
            Synchronize Cached Reports ({cachedReports.length})
          </button>
        </div>

        {/* SMS Fallback Generator */}
        <div className="bg-slate-800/80 border border-slate-700 rounded-2xl p-5 shadow-xl">
          <h3 className="text-sm font-bold text-white flex items-center mb-2">
            <MessageSquare className="w-4 h-4 text-emerald-400 mr-2" />
            SMS Fallback Payload
          </h3>
          <p className="text-xs text-slate-400 mb-2">
            Section 3.2.6: Formats report for cellular text fallback when 4G/5G data is down:
          </p>
          <div className="p-2.5 rounded-lg bg-slate-950 border border-slate-800 font-mono text-[11px] text-emerald-400 break-all">
            {formatSMSFallback({
              disaster_type: 'flood',
              latitude: parseFloat(lat) || 28.6692,
              longitude: parseFloat(lng) || 77.4538,
              victims_count: victims,
              description: description || 'Rising water emergency',
            })}
          </div>
        </div>

      </div>
    </div>
  );
};
