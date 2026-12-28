// LifeLine Live Rescue & Relief Tracker JS Engine - Unified Citizen & Authority Tracking
let trackMap = null;
let victimMarker = null;
let unitMarker = null;
let stationMarker = null;
let trajectoryLine = null;
let nearbyMarkersLayer = null;
let activeNearbyTab = 'stations';
let lastNearbyData = null;
let lastLiveFetchCode = null;
let currentIncidentCode = null;
let pollInterval = null;
let allIncidents = [];
let hasFitBounds = false;

document.addEventListener("DOMContentLoaded", () => {
  detectInterfaceMode();
  setupLookupControls();
  setupNearbyControls();
  initIncidentResolution();
});

function setupNearbyControls() {
  document.querySelectorAll('.nr-tab').forEach(btn => {
    btn.addEventListener('click', () => {
      activeNearbyTab = btn.dataset.nrTab || 'stations';
      document.querySelectorAll('.nr-tab').forEach(b => {
        if (b.dataset.nrTab === activeNearbyTab) {
          b.className = "nr-tab px-3 py-1.5 rounded-lg bg-slate-900 text-white border border-slate-900 cursor-pointer";
        } else {
          b.className = "nr-tab px-3 py-1.5 rounded-lg bg-slate-100 text-slate-700 border border-slate-200 hover:bg-slate-200 cursor-pointer";
        }
      });
      if (lastNearbyData) renderNearestResources(lastNearbyData);
    });
  });

  const refreshBtn = document.getElementById('refreshNearbyBtn');
  if (refreshBtn) {
    refreshBtn.addEventListener('click', () => fetchLiveNearbyForCurrent(true));
  }

  ['reallocateNearestBtn', 'cardReallocateBtn'].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.addEventListener('click', reallocateNearestUnit);
  });
}

async function fetchLiveNearbyForCurrent(force = false) {
  if (!currentIncidentCode) return;
  if (!force && lastLiveFetchCode === currentIncidentCode) return;
  lastLiveFetchCode = currentIncidentCode;

  const btn = document.getElementById('refreshNearbyBtn');
  if (btn) {
    btn.disabled = true;
    btn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Searching Nearby...`;
  }
  try {
    const res = await fetch(`/api/incidents/${encodeURIComponent(currentIncidentCode)}/nearby-resources`);
    if (res.ok) {
      const data = await res.json();
      lastNearbyData = data;
      renderNearestResources(data);
    }
  } catch (err) {
    console.warn("Live nearby resource lookup skipped:", err);
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = `<i class="fa-solid fa-rotate"></i> Find Live Nearby`;
    }
  }
}

async function reallocateNearestUnit() {
  if (!currentIncidentCode) return;
  const btns = ['reallocateNearestBtn', 'cardReallocateBtn']
    .map(id => document.getElementById(id))
    .filter(Boolean);
  btns.forEach(b => {
    b.disabled = true;
    b.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Re-allocating...`;
  });
  try {
    const res = await fetch(`/api/incidents/${encodeURIComponent(currentIncidentCode)}/reallocate-nearest`, {
      method: 'POST',
    });
    const data = await res.json();
    if (res.ok) {
      hasFitBounds = false;
      lastLiveFetchCode = null;
      if (data.nearest_resources) {
        lastNearbyData = data.nearest_resources;
        renderNearestResources(data.nearest_resources);
      }
      await fetchIncidentTracker();
      await fetchAllIncidents();
      await fetchLiveNearbyForCurrent(true);
    } else {
      alert(data.detail || "Unable to re-allocate nearest unit.");
    }
  } catch (err) {
    alert("Re-allocation request failed. Please check server connection.");
  } finally {
    const b1 = document.getElementById('reallocateNearestBtn');
    const b2 = document.getElementById('cardReallocateBtn');
    if (b1) {
      b1.disabled = false;
      b1.innerHTML = `<i class="fa-solid fa-location-arrow"></i> Re-allocate Nearest Unit Now`;
    }
    if (b2) {
      b2.disabled = false;
      b2.innerHTML = `<i class="fa-solid fa-bolt"></i> Dispatch Nearest`;
    }
  }
}

function escapeHtml(str) {
  return String(str || '').replace(/[&<>"']/g, ch => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  }[ch]));
}

function renderNearestResources(nr) {
  if (!nr) return;
  const stations = nr.nearest_stations || [];
  const hospitals = nr.nearest_hospitals || [];
  const shelters = nr.nearest_shelters || [];

  const sc = document.getElementById('nrStationsCount');
  const hc = document.getElementById('nrHospitalsCount');
  const shc = document.getElementById('nrSheltersCount');
  if (sc) sc.innerText = stations.length;
  if (hc) hc.innerText = hospitals.length;
  if (shc) shc.innerText = shelters.length;

  const summary = document.getElementById('nearestSummaryText');
  if (summary && stations.length > 0) {
    const cs = stations[0];
    const ch = hospitals[0];
    summary.innerText = `Closest station: ${cs.distance_km.toFixed(2)} km (${cs.eta_minutes.toFixed(1)} mins)` +
      (ch ? ` • Closest hospital: ${ch.distance_km.toFixed(2)} km` : '');
  }

  const listEl = document.getElementById('nearestResourcesList');
  if (listEl) {
    const items = activeNearbyTab === 'hospitals' ? hospitals : activeNearbyTab === 'shelters' ? shelters : stations;
    if (!items.length) {
      listEl.innerHTML = `<div class="text-slate-400 italic col-span-full py-4 text-center">No nearby ${activeNearbyTab} found yet. Click "Find Live Nearby" to search OpenStreetMap.</div>`;
    } else {
      listEl.innerHTML = items.map((item, idx) => {
        const isLive = /OpenStreetMap/i.test(item.source || '');
        const badgeClass = item.is_assigned
          ? 'bg-emerald-100 text-emerald-800 border-emerald-300'
          : isLive
            ? 'bg-sky-50 text-sky-700 border-sky-200'
            : 'bg-slate-100 text-slate-600 border-slate-200';
        const badgeText = item.is_assigned ? 'DISPATCHED' : (isLive ? 'LIVE OSM' : `#${idx + 1} NEAREST`);
        const boxClass = activeNearbyTab === 'hospitals'
          ? 'text-emerald-600 bg-emerald-50 border-emerald-200'
          : activeNearbyTab === 'shelters'
            ? 'text-teal-600 bg-teal-50 border-teal-200'
            : 'text-indigo-600 bg-indigo-50 border-indigo-200';
        const iGlyph = activeNearbyTab === 'hospitals'
          ? 'fa-solid fa-hospital'
          : activeNearbyTab === 'shelters'
            ? 'fa-solid fa-house-flag'
            : 'fa-solid fa-building-shield';
        const telHref = `tel:${String(item.contact_number || '112').replace(/[^0-9+]/g, '')}`;
        return `
          <div class="p-3.5 rounded-xl border ${item.is_assigned ? 'border-emerald-300 bg-emerald-50/40' : 'border-slate-200 bg-slate-50/70'} flex flex-col justify-between gap-2">
            <div class="flex items-start justify-between gap-2">
              <div class="flex items-start gap-2.5 min-w-0">
                <div class="w-8 h-8 rounded-lg border flex items-center justify-center shrink-0 text-sm ${boxClass}"><i class="${iGlyph}"></i></div>
                <div class="min-w-0">
                  <div class="font-bold text-slate-900 leading-snug truncate" title="${escapeHtml(item.name)}">${escapeHtml(item.name)}</div>
                  <div class="text-[11px] text-slate-500 truncate">${escapeHtml(item.type)}</div>
                </div>
              </div>
              <span class="px-1.5 py-0.5 rounded border text-[9px] font-bold shrink-0 ${badgeClass}">${badgeText}</span>
            </div>
            <div class="text-[11px] text-slate-600 truncate" title="${escapeHtml(item.address)}">
              <i class="fa-solid fa-location-dot text-slate-400 mr-1"></i>${escapeHtml(item.address)}
            </div>
            <div class="flex items-center justify-between pt-1.5 border-t border-slate-200/80 text-[11px]">
              <span class="font-bold text-slate-900">${Number(item.distance_km).toFixed(2)} km <span class="text-emerald-700 font-semibold">• ~${Number(item.eta_minutes).toFixed(1)} min</span></span>
              <a href="${telHref}" class="font-mono text-indigo-700 hover:underline font-semibold truncate max-w-[110px]" title="${escapeHtml(item.contact_number)}">
                <i class="fa-solid fa-phone mr-0.5"></i>${escapeHtml(item.contact_number || '112')}
              </a>
            </div>
          </div>`;
      }).join('');
    }
  }

  // Plot nearby resources on Leaflet map
  if (trackMap) {
    if (!nearbyMarkersLayer) {
      nearbyMarkersLayer = L.layerGroup().addTo(trackMap);
    } else {
      nearbyMarkersLayer.clearLayers();
    }

    stations.slice(0, 5).forEach(st => {
      if (st.is_assigned || !st.latitude || !st.longitude) return;
      const icon = L.divIcon({
        className: 'nr-st-pin',
        html: `<div style="background:#4f46e5;width:20px;height:20px;border-radius:6px;border:2px solid white;display:flex;align-items:center;justify-content:center;color:white;font-size:10px;opacity:0.9;"><i class="fa-solid fa-shield-halved"></i></div>`,
        iconSize: [20, 20]
      });
      L.marker([st.latitude, st.longitude], { icon })
        .bindPopup(`<b>${escapeHtml(st.name)}</b><br>${escapeHtml(st.type)}<br><b>${st.distance_km.toFixed(2)} km</b> (~${st.eta_minutes.toFixed(1)} min)`)
        .addTo(nearbyMarkersLayer);
    });

    hospitals.slice(0, 4).forEach(h => {
      if (!h.latitude || !h.longitude) return;
      const icon = L.divIcon({
        className: 'nr-h-pin',
        html: `<div style="background:#059669;width:20px;height:20px;border-radius:50%;border:2px solid white;display:flex;align-items:center;justify-content:center;color:white;font-size:10px;font-weight:bold;">H</div>`,
        iconSize: [20, 20]
      });
      L.marker([h.latitude, h.longitude], { icon })
        .bindPopup(`<b>${escapeHtml(h.name)}</b><br>${escapeHtml(h.status || h.type)}<br><b>${h.distance_km.toFixed(2)} km</b> (~${h.eta_minutes.toFixed(1)} min)`)
        .addTo(nearbyMarkersLayer);
    });

    shelters.slice(0, 3).forEach(sh => {
      if (!sh.latitude || !sh.longitude) return;
      const icon = L.divIcon({
        className: 'nr-sh-pin',
        html: `<div style="background:#0d9488;width:19px;height:19px;border-radius:5px;border:2px solid white;display:flex;align-items:center;justify-content:center;color:white;font-size:9px;"><i class="fa-solid fa-house-flag"></i></div>`,
        iconSize: [19, 19]
      });
      L.marker([sh.latitude, sh.longitude], { icon })
        .bindPopup(`<b>${escapeHtml(sh.name)}</b><br>${escapeHtml(sh.status || sh.type)}<br><b>${sh.distance_km.toFixed(2)} km</b> (~${sh.eta_minutes.toFixed(1)} min)`)
        .addTo(nearbyMarkersLayer);
    });
  }
}

function detectInterfaceMode() {
  const isCommandCenter = window.location.port === '8001' || window.location.pathname.startsWith('/admin');
  const backToAdminBtn = document.getElementById('backToAdminBtn');
  const reportEmergencyNavBtn = document.getElementById('reportEmergencyNavBtn');

  if (isCommandCenter) {
    if (backToAdminBtn) backToAdminBtn.classList.remove('hidden');
    if (reportEmergencyNavBtn) reportEmergencyNavBtn.classList.add('hidden');
  } else {
    if (backToAdminBtn) backToAdminBtn.classList.add('hidden');
    if (reportEmergencyNavBtn) reportEmergencyNavBtn.classList.remove('hidden');
  }
}

async function initIncidentResolution() {
  const urlParams = new URLSearchParams(window.location.search);
  const codeParam = urlParams.get('id');

  // 1. Resolve from URL param
  if (codeParam && codeParam.trim()) {
    currentIncidentCode = codeParam.trim();
    try {
      localStorage.setItem('lifeline_active_incident', JSON.stringify({ code: currentIncidentCode }));
    } catch (e) {}
  } else {
    // 2. Resolve from personal report in localStorage
    try {
      const saved = localStorage.getItem('lifeline_active_incident');
      if (saved) {
        const parsed = JSON.parse(saved);
        if (parsed && (parsed.code || parsed.incident_code)) {
          currentIncidentCode = (parsed.code || parsed.incident_code).trim();
        }
      }
    } catch (e) {}
  }

  // 3. Fetch all active incidents to populate the incident switcher dropdown
  await fetchAllIncidents();

  // 4. If still no incident code resolved, fallback to latest active incident from server
  if (!currentIncidentCode && allIncidents.length > 0) {
    currentIncidentCode = allIncidents[0].incident_code;
    window.history.replaceState(null, '', `/track?id=${currentIncidentCode}`);
  }

  const noReportState = document.getElementById('noReportState');
  const activeReportState = document.getElementById('activeReportState');
  const incidentCodeDisplay = document.getElementById('incidentCodeDisplay');

  if (!currentIncidentCode) {
    // Only show No Report state if the entire database has zero incidents
    if (noReportState) noReportState.classList.remove('hidden');
    if (activeReportState) activeReportState.classList.add('hidden');
  } else {
    if (noReportState) noReportState.classList.add('hidden');
    if (activeReportState) activeReportState.classList.remove('hidden');
    if (incidentCodeDisplay) incidentCodeDisplay.innerText = currentIncidentCode;

    initTrackMap();
    fetchIncidentTracker();
    connectWebSocket();

    if (pollInterval) clearInterval(pollInterval);
    pollInterval = setInterval(fetchIncidentTracker, 3000);
  }
}

async function fetchAllIncidents() {
  try {
    const res = await fetch('/api/incidents');
    if (!res.ok) return;
    const data = await res.json();
    allIncidents = data.incidents || [];

    const select = document.getElementById('activeIncidentSelect');
    if (!select) return;

    if (allIncidents.length === 0) {
      select.innerHTML = '<option value="">No Active Operations</option>';
      return;
    }

    select.innerHTML = allIncidents.map(inc => {
      const unitTag = inc.assigned_unit ? `[${inc.assigned_unit}]` : '[Queued]';
      const sev = typeof inc.severity === 'number' ? inc.severity.toFixed(1) : '3.5';
      return `<option value="${escapeHtml(inc.incident_code)}" ${inc.incident_code === currentIncidentCode ? 'selected' : ''}>
        ${escapeHtml(inc.incident_code)} • ${escapeHtml(inc.category)} (${sev}) ${escapeHtml(unitTag)}
      </option>`;
    }).join('');

    select.onchange = () => {
      const chosen = select.value;
      if (chosen && chosen !== currentIncidentCode) {
        currentIncidentCode = chosen;
        hasFitBounds = false;
        lastNearbyData = null;
        lastLiveFetchCode = null;
        try {
          localStorage.setItem('lifeline_active_incident', JSON.stringify({ code: chosen }));
        } catch (e) {}
        window.history.replaceState(null, '', `/track?id=${chosen}`);
        fetchIncidentTracker();
      }
    };
  } catch (err) {
    console.error("Error fetching incidents list:", err);
  }
}

function initTrackMap() {
  if (trackMap) {
    setTimeout(() => { if (trackMap) trackMap.invalidateSize(); }, 150);
    return;
  }
  const mapEl = document.getElementById('trackMap');
  if (!mapEl) return;

  trackMap = L.map('trackMap').setView([28.6752, 77.5020], 14);
  
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
  }).addTo(trackMap);

  setTimeout(() => { if (trackMap) trackMap.invalidateSize(); }, 200);
  setTimeout(() => { if (trackMap) trackMap.invalidateSize(); }, 600);
}

function setupLookupControls() {
  const toggleBtn = document.getElementById('toggleSearchBtn');
  const headerLookupBtn = document.getElementById('headerLookupBtn');
  const lookupContainer = document.getElementById('lookupContainer');
  const lookupSubmitBtn = document.getElementById('lookupSubmitBtn');
  const lookupInput = document.getElementById('lookupInput');
  const lookupMsg = document.getElementById('lookupMsg');

  function toggleLookup() {
    if (!lookupContainer) return;
    lookupContainer.classList.toggle('hidden');
    if (!lookupContainer.classList.contains('hidden') && lookupInput) {
      lookupInput.focus();
    }
  }

  if (toggleBtn) toggleBtn.addEventListener('click', toggleLookup);
  if (headerLookupBtn) headerLookupBtn.addEventListener('click', toggleLookup);

  async function performLookup() {
    if (!lookupInput) return;
    const q = lookupInput.value.trim();
    if (!q) {
      if (lookupMsg) {
        lookupMsg.className = "text-xs p-3 rounded-xl border bg-amber-950/60 border-amber-800 text-amber-300 block";
        lookupMsg.innerText = "Please enter an incident code (e.g. INC-2026-0003) or phone number.";
      }
      return;
    }

    if (lookupSubmitBtn) {
      lookupSubmitBtn.disabled = true;
      lookupSubmitBtn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Searching...`;
    }

    try {
      const res = await fetch(`/api/incidents/lookup?query=${encodeURIComponent(q)}`);
      const data = await res.json();

      if (res.ok && data.incident) {
        const foundCode = data.incident.incident_code;
        currentIncidentCode = foundCode;
        hasFitBounds = false;
        lastNearbyData = null;
        lastLiveFetchCode = null;

        try {
          localStorage.setItem('lifeline_active_incident', JSON.stringify({ code: foundCode }));
        } catch (e) {}

        window.history.replaceState(null, '', `/track?id=${foundCode}`);
        if (lookupMsg) lookupMsg.classList.add('hidden');
        if (lookupContainer) lookupContainer.classList.add('hidden');

        const activeReportState = document.getElementById('activeReportState');
        const noReportState = document.getElementById('noReportState');
        if (activeReportState) activeReportState.classList.remove('hidden');
        if (noReportState) noReportState.classList.add('hidden');

        initTrackMap();
        fetchIncidentTracker();
        fetchAllIncidents();
      } else {
        if (lookupMsg) {
          lookupMsg.className = "text-xs p-3 rounded-xl border bg-red-950/60 border-red-800 text-red-300 block";
          lookupMsg.innerText = `No emergency report found for "${q}". Please check the incident code or phone number.`;
        }
      }
    } catch (err) {
      if (lookupMsg) {
        lookupMsg.className = "text-xs p-3 rounded-xl border bg-red-950/60 border-red-800 text-red-300 block";
        lookupMsg.innerText = "Lookup request failed. Check server connection.";
      }
    } finally {
      if (lookupSubmitBtn) {
        lookupSubmitBtn.disabled = false;
        lookupSubmitBtn.innerHTML = `<i class="fa-solid fa-search"></i> Find Report`;
      }
    }
  }

  if (lookupSubmitBtn) lookupSubmitBtn.addEventListener('click', performLookup);
  if (lookupInput) {
    lookupInput.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') {
        e.preventDefault();
        performLookup();
      }
    });
  }
}

function haversine(lat1, lon1, lat2, lon2) {
  const R = 6371.0;
  const dLat = (lat2 - lat1) * Math.PI / 180;
  const dLon = (lon2 - lon1) * Math.PI / 180;
  const a = Math.sin(dLat / 2) * Math.sin(dLat / 2) +
            Math.cos(lat1 * Math.PI / 180) * Math.cos(lat2 * Math.PI / 180) *
            Math.sin(dLon / 2) * Math.sin(dLon / 2);
  return R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

async function fetchIncidentTracker() {
  if (!currentIncidentCode) return;

  try {
    const res = await fetch(`/api/incidents/${encodeURIComponent(currentIncidentCode)}`);
    if (!res.ok) {
      document.getElementById('etaTitle').innerText = "Incident Not Found";
      document.getElementById('etaSub').innerText = "Unable to locate tracking data for this code. Please verify.";
      return;
    }

    const data = await res.json();
    const inc = data.incident;
    const unit = data.assigned_unit;
    const disp = data.dispatch;
    const station = data.station;

    // Distant / stale dispatch alert banner
    const distBanner = document.getElementById('distantDispatchBanner');
    const distMsg = document.getElementById('distantDispatchMsg');
    if (distBanner) {
      if (data.is_distant_dispatch && disp) {
        distBanner.classList.remove('hidden');
        if (distMsg) {
          const closestKm = data.nearest_resources && typeof data.nearest_resources.closest_station_km === 'number'
            ? `${data.nearest_resources.closest_station_km.toFixed(2)} km`
            : 'nearby';
          distMsg.innerText = `Currently assigned unit ${disp.unit_code} is ${disp.distance_km.toFixed(2)} km away (~${disp.travel_time_minutes.toFixed(1)} mins). Nearest available resource is only ${closestKm} away.`;
        }
      } else {
        distBanner.classList.add('hidden');
      }
    }

    // Render DB-backed nearest resources immediately, then enrich once with live OSM
    if (data.nearest_resources && (!lastNearbyData || lastLiveFetchCode !== currentIncidentCode)) {
      lastNearbyData = data.nearest_resources;
      renderNearestResources(data.nearest_resources);
    }
    if (lastLiveFetchCode !== currentIncidentCode) {
      fetchLiveNearbyForCurrent(false);
    }

    // Reporter Info Display
    const nameEl = document.getElementById('reporterNameDisplay');
    const phoneEl = document.getElementById('reporterPhoneDisplay');
    const catBadge = document.getElementById('categoryBadge');
    const timeEl = document.getElementById('reportedTimeDisplay');

    if (nameEl) nameEl.innerText = inc.reporter_name ? `Reported by ${inc.reporter_name}` : 'Disaster Distress Operation';
    if (phoneEl) phoneEl.innerText = inc.reporter_phone || 'Emergency Direct Line';
    if (catBadge) catBadge.innerText = inc.category || 'Disaster Alert';
    if (timeEl && inc.created_at) {
      const dt = new Date(inc.created_at);
      timeEl.innerText = isNaN(dt.getTime()) ? inc.created_at : dt.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    }

    document.getElementById('lastUpdatedText').innerText = "Live tracking updated at " + new Date().toLocaleTimeString();
    document.getElementById('incidentDesc').innerText = inc.description || "No situation description provided.";
    document.getElementById('demandsText').innerText = inc.demands || (inc.needs ? `Services Needed: ${inc.needs}` : "Standard Disaster Emergency Relief");

    // Render Evidence Media
    renderEvidenceMedia(inc.image_url, inc.video_url);

    // Victim Disaster Coordinates
    const vLat = parseFloat(inc.latitude);
    const vLng = parseFloat(inc.longitude);

    if (trackMap && !isNaN(vLat) && !isNaN(vLng)) {
      if (!victimMarker) {
        const vIcon = L.divIcon({
          className: 'v-pin',
          html: `<div style="background-color:#ef4444; width:24px; height:24px; border-radius:50%; border:2px solid white; box-shadow:0 0 16px #ef4444; display:flex; align-items:center; justify-content:center; color:white; font-size:11px;"><i class="fa-solid fa-location-dot"></i></div>`,
          iconSize: [24, 24]
        });
        victimMarker = L.marker([vLat, vLng], { icon: vIcon }).addTo(trackMap).bindPopup(`<b>Disaster Location</b><br>${inc.category || 'Emergency'}`);
        trackMap.setView([vLat, vLng], 14);
      } else {
        victimMarker.setLatLng([vLat, vLng]);
      }
    }

    // Populate Nearest Emergency Station Origin Card
    const stationCard = document.getElementById('stationCard');
    if (station || (disp && disp.station_name)) {
      if (stationCard) stationCard.classList.remove('hidden');
      const stName = (station && station.name) || disp.station_name || "Emergency Response Base";
      const stCode = (station && station.station_code) || disp.station_code || "STATION-01";
      const stAddress = (station && station.address) || "Regional Emergency Logistics Hub";
      const stPhone = (station && station.contact_number) || "+91 120-2734101";
      const stType = (station && station.station_type) || "Disaster Response Depot";

      const nameEl = document.getElementById('stationNameDisplay');
      const codeEl = document.getElementById('stationCodeDisplay');
      const addrEl = document.getElementById('stationAddressDisplay');
      const phoneEl = document.getElementById('stationPhoneDisplay');
      const distEl = document.getElementById('stationDistDisplay');
      const vehTypeEl = document.getElementById('vehicleTypeDisplay');
      const transitEtaEl = document.getElementById('transitEtaDisplay');
      const iconEl = document.getElementById('stationIcon');

      if (nameEl) nameEl.innerText = stName;
      if (codeEl) codeEl.innerText = stCode;
      if (addrEl) addrEl.innerText = `${stType} • ${stAddress}`;
      if (phoneEl) {
        phoneEl.innerText = stPhone;
        phoneEl.href = `tel:${stPhone.replace(/[^0-9+]/g, '')}`;
      }

      let sDistKm = (disp && typeof disp.distance_km === 'number') ? disp.distance_km : 0;
      if (station && station.latitude && station.longitude && !isNaN(vLat) && !isNaN(vLng)) {
        sDistKm = haversine(station.latitude, station.longitude, vLat, vLng);
      }
      if (distEl) distEl.innerText = `${sDistKm.toFixed(2)} km from disaster site`;
      if (vehTypeEl) vehTypeEl.innerText = unit ? `${unit.type} (${unit.unit_code})` : (inc.assigned_unit_code || 'Dispatched Team');
      if (transitEtaEl) {
        const tTime = (disp && typeof disp.travel_time_minutes === 'number') ? disp.travel_time_minutes.toFixed(1) : ((sDistKm / 40.0) * 60.0).toFixed(1);
        transitEtaEl.innerText = `${tTime} mins fastest arrival`;
      }

      if (iconEl) {
        if (/fire/i.test(stType)) iconEl.className = 'fa-solid fa-fire-flame-curved text-amber-400';
        else if (/water|boat|flood/i.test(stType)) iconEl.className = 'fa-solid fa-sailboat text-blue-400';
        else if (/trauma|medical|hospital/i.test(stType)) iconEl.className = 'fa-solid fa-hospital text-emerald-400';
        else if (/ndrf|search|collapse/i.test(stType)) iconEl.className = 'fa-solid fa-person-digging text-purple-400';
        else iconEl.className = 'fa-solid fa-building-shield text-indigo-400';
      }

      // Render Station Marker on Leaflet Map
      if (trackMap && station && station.latitude && station.longitude) {
        const sLat = parseFloat(station.latitude);
        const sLng = parseFloat(station.longitude);
        if (!isNaN(sLat) && !isNaN(sLng)) {
          if (!stationMarker) {
            const sIcon = L.divIcon({
              className: 's-pin',
              html: `<div style="background-color:#6366f1; width:30px; height:30px; border-radius:8px; border:2px solid white; display:flex; align-items:center; justify-content:center; color:white; font-size:13px; box-shadow:0 4px 14px rgba(99,102,241,0.7);"><i class="fa-solid fa-building-shield"></i></div>`,
              iconSize: [30, 30]
            });
            stationMarker = L.marker([sLat, sLng], { icon: sIcon }).addTo(trackMap).bindPopup(`<b>Nearest Station: ${stName}</b><br>${stType}`);
          } else {
            stationMarker.setLatLng([sLat, sLng]);
          }
        }
      }
    }

    // Populate On-Board Life-Saving Supplies Card
    const suppliesCard = document.getElementById('suppliesCard');
    const pillsContainer = document.getElementById('suppliesPillsContainer');
    const suppliesText = (disp && disp.supplies_dispatched) || (unit && unit.supplies_payload) || null;

    if (suppliesCard && pillsContainer) {
      if (suppliesText) {
        suppliesCard.classList.remove('hidden');
        const items = suppliesText.split(',').map(s => s.trim()).filter(Boolean);
        pillsContainer.innerHTML = items.map(item => {
          let icon = 'fa-solid fa-box-open text-amber-400';
          const lower = item.toLowerCase();
          if (/oxygen|ventilator|breathing/.test(lower)) icon = 'fa-solid fa-lungs text-cyan-400';
          else if (/defibrillator|aed|cardiac|heart/.test(lower)) icon = 'fa-solid fa-heart-pulse text-red-400';
          else if (/trauma|bandage|first aid|burn|dressing|splint/.test(lower)) icon = 'fa-solid fa-kit-medical text-rose-400';
          else if (/lifejacket|buoy|raft|boat|diving|pfd/.test(lower)) icon = 'fa-solid fa-life-ring text-amber-400';
          else if (/water|bottle|jerry can|filtration|purification/.test(lower)) icon = 'fa-solid fa-bottle-water text-sky-400';
          else if (/food|ration|meal/.test(lower)) icon = 'fa-solid fa-utensils text-emerald-400';
          else if (/foam|extinguisher|fire/.test(lower)) icon = 'fa-solid fa-fire-extinguisher text-amber-500';
          else if (/ladder|cutter|spreader|hydraulic/.test(lower)) icon = 'fa-solid fa-screwdriver-wrench text-orange-400';
          else if (/radar|sensor|sonar|acoustic/.test(lower)) icon = 'fa-solid fa-satellite-dish text-violet-400';
          else if (/blanket|tent|shelter/.test(lower)) icon = 'fa-solid fa-campground text-teal-400';
          else if (/stretcher/.test(lower)) icon = 'fa-solid fa-bed text-indigo-400';

          return `<span class="bg-slate-900 text-slate-100 border border-slate-300 px-3 py-1.5 rounded-xl text-xs font-semibold flex items-center gap-2 shadow-sm">
            <i class="${icon}"></i> ${escapeHtml(item)}
          </span>`;
        }).join('');
      } else {
        suppliesCard.classList.add('hidden');
      }
    }

    // Update Assigned Rescue Unit & Trajectory
    if (unit || inc.assigned_unit_code) {
      const unitCode = unit ? unit.unit_code : inc.assigned_unit_code;
      const uLat = unit ? parseFloat(unit.latitude) : (vLat + 0.012);
      const uLng = unit ? parseFloat(unit.longitude) : (vLng + 0.012);
      const speed = unit ? parseFloat(unit.speed_kmh) : 35.0;
      const uType = unit ? unit.type : 'Emergency Rescue Vehicle';
      const originStation = (station && station.name) || (disp && disp.station_name) || 'Nearest Station';

      const distKm = (!isNaN(uLat) && !isNaN(vLat)) ? haversine(uLat, uLng, vLat, vLng) : 0;
      const timeMins = (disp && typeof disp.travel_time_minutes === 'number') ? disp.travel_time_minutes : ((distKm / Math.max(10.0, speed)) * 60.0);

      document.getElementById('etaTitle').innerText = `ETA: ${timeMins.toFixed(1)} Minutes`;
      document.getElementById('etaSub').innerText = `Dispatched from ${originStation}. Unit ${unitCode} (${uType}) is en route to location.`;
      document.getElementById('distDisplay').innerText = `${distKm.toFixed(2)} km`;
      document.getElementById('unitCodeDisplay').innerText = unitCode;

      if (trackMap && !isNaN(uLat) && !isNaN(uLng)) {
        if (!unitMarker) {
          const uIcon = L.divIcon({
            className: 'u-pin',
            html: `<div style="background-color:#3b82f6; width:28px; height:28px; border-radius:8px; border:2px solid white; display:flex; align-items:center; justify-content:center; color:white; font-size:13px; box-shadow:0 4px 14px rgba(59,130,246,0.6);"><i class="fa-solid fa-truck-fast"></i></div>`,
            iconSize: [28, 28]
          });
          unitMarker = L.marker([uLat, uLng], { icon: uIcon }).addTo(trackMap).bindPopup(`<b>Rescue Unit: ${unitCode}</b><br>${uType}`);
        } else {
          unitMarker.setLatLng([uLat, uLng]);
        }

        if (trajectoryLine) trackMap.removeLayer(trajectoryLine);

        // Path points: Station (if present) -> Unit -> Victim
        const pathPoints = [];
        if (station && station.latitude && station.longitude) {
          pathPoints.push([parseFloat(station.latitude), parseFloat(station.longitude)]);
        }
        pathPoints.push([uLat, uLng]);
        if (!isNaN(vLat) && !isNaN(vLng)) {
          pathPoints.push([vLat, vLng]);
        }

        trajectoryLine = L.polyline(pathPoints, {
          color: '#f59e0b',
          weight: 4,
          dashArray: '6, 8'
        }).addTo(trackMap);

        // Enhance polyline with real OSRM road-network geometry (cached, graceful fallback)
        if (!isNaN(vLat) && !isNaN(vLng) && distKm > 0.15 && distKm < 500) {
          drawOsrmRouteIfAvailable(uLat, uLng, vLat, vLng);
        }

        if (!hasFitBounds && pathPoints.length > 1) {
          trackMap.fitBounds(pathPoints, { padding: [40, 40] });
          hasFitBounds = true;
        }
      }

      // Update Stepper Progress from real backend incident status
      const st = String(inc.status || '').toUpperCase();
      const step3 = document.getElementById('step3');
      const step4 = document.getElementById('step4');
      if (step3) {
        if (['DISPATCHED', 'EN_ROUTE', 'ON_SCENE', 'RESOLVED'].includes(st)) {
          step3.className = "p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 font-bold flex flex-col items-center gap-1.5";
          const lbl = st === 'EN_ROUTE' ? '3. Team En Route' : '3. Rescue Team Sent';
          step3.innerHTML = `<i class="fa-solid fa-circle-check text-emerald-500 text-lg"></i><span>${lbl}</span>`;
        }
      }
      if (step4) {
        if (['ON_SCENE', 'RESOLVED'].includes(st) || distKm <= 0.1) {
          step4.className = "p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 font-bold flex flex-col items-center gap-1.5";
          const lbl = st === 'RESOLVED' ? '4. Resolved & Cleared' : '4. Rescue Team Arrived';
          step4.innerHTML = `<i class="fa-solid fa-flag-checkered text-emerald-500 text-lg"></i><span>${lbl}</span>`;
        } else {
          step4.className = "p-3 rounded-xl bg-slate-100 border border-slate-200 text-slate-500 font-medium flex flex-col items-center gap-1.5";
          step4.innerHTML = `<i class="fa-solid fa-flag-checkered text-slate-400 text-lg"></i><span>4. Rescue Team Arrived</span>`;
        }
      }

    } else {
      document.getElementById('etaTitle').innerText = "Dispatch Pending";
      document.getElementById('etaSub').innerText = "Your emergency alert has been prioritized and is queued for resource allocation.";
      document.getElementById('distDisplay').innerText = "Queued";
      document.getElementById('unitCodeDisplay').innerText = "Dispatch Pending";
    }

  } catch (err) {
    console.error("Tracking error:", err);
  }
}

function renderEvidenceMedia(imageUrl, videoUrl) {
  const box = document.getElementById('evidenceMediaBox');
  const grid = document.getElementById('evidenceGrid');
  if (!box || !grid) return;

  const images = (imageUrl || '').split(',').map(s => s.trim()).filter(Boolean);
  const videos = (videoUrl || '').split(',').map(s => s.trim()).filter(Boolean);

  if (images.length === 0 && videos.length === 0) {
    box.classList.add('hidden');
    return;
  }

  box.classList.remove('hidden');
  grid.innerHTML = '';

  images.forEach(imgSrc => {
    const card = document.createElement('div');
    card.className = "relative rounded-xl overflow-hidden bg-black border border-slate-200 h-40";
    card.innerHTML = `
      <img src="${imgSrc}" class="w-full h-full object-cover cursor-pointer hover:scale-105 transition" onclick="window.open('${imgSrc}', '_blank')">
      <span class="absolute top-2 left-2 bg-blue-600/90 text-white text-[10px] font-bold px-2 py-0.5 rounded-md flex items-center gap-1">
        <i class="fa-solid fa-camera"></i> Photo
      </span>
    `;
    grid.appendChild(card);
  });

  videos.forEach(vidSrc => {
    const card = document.createElement('div');
    card.className = "relative rounded-xl overflow-hidden bg-black border border-slate-200 h-40";
    card.innerHTML = `
      <video src="${vidSrc}" controls class="w-full h-full object-cover"></video>
      <span class="absolute top-2 left-2 bg-red-600/90 text-white text-[10px] font-bold px-2 py-0.5 rounded-md flex items-center gap-1">
        <i class="fa-solid fa-video"></i> Video
      </span>
    `;
    grid.appendChild(card);
  });
}

const _osrmCache = {};
async function drawOsrmRouteIfAvailable(sLat, sLng, eLat, eLng) {
  const key = `${sLat.toFixed(3)},${sLng.toFixed(3)}->${eLat.toFixed(3)},${eLng.toFixed(3)}`;
  let coords = _osrmCache[key];
  if (!coords) {
    try {
      const url = `https://router.project-osrm.org/route/v1/driving/${sLng},${sLat};${eLng},${eLat}?overview=full&geometries=geojson`;
      const res = await fetch(url);
      if (!res.ok) return;
      const data = await res.json();
      const line = data.routes && data.routes[0] && data.routes[0].geometry && data.routes[0].geometry.coordinates;
      if (Array.isArray(line) && line.length > 1) {
        coords = line.map(([lon, lat]) => [lat, lon]);
        _osrmCache[key] = coords;
      }
    } catch (e) {
      return;
    }
  }
  if (coords && trackMap) {
    if (trajectoryLine) trackMap.removeLayer(trajectoryLine);
    trajectoryLine = L.polyline(coords, {
      color: '#2563eb',
      weight: 4,
      opacity: 0.9
    }).addTo(trackMap);
  }
}

function connectWebSocket() {
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  const wsUrl = `${protocol}//${window.location.host}/ws`;
  try {
    const ws = new WebSocket(wsUrl);
    ws.onmessage = () => {
      fetchIncidentTracker();
      fetchAllIncidents();
    };
    ws.onclose = () => {
      setTimeout(connectWebSocket, 3000);
    };
    ws.onerror = () => ws.close();
  } catch (e) {
    setTimeout(connectWebSocket, 5000);
  }
}
