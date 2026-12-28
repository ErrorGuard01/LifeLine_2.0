import json
import logging
import math
import time
import urllib.parse
import urllib.request
from typing import Dict, Any, List, Optional, Tuple
from sqlalchemy.orm import Session

from backend.app.models.models import EmergencyStation, Unit, Hospital, Shelter

logger = logging.getLogger("lifeline.nearby_locator")

OVERPASS_ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]

# Simple in-memory cache keyed by (round(lat, 2), round(lon, 2), radius_km)
_OSM_CACHE: Dict[Tuple[float, float, int], Tuple[float, Dict[str, List[Dict[str, Any]]]]] = {}
_CACHE_TTL_SECONDS = 1800  # 30 minutes


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2.0) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2.0) ** 2
    )
    return R * 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


def _estimate_eta_min(dist_km: float, speed_kmh: float = 40.0) -> float:
    return round(max(1.5, (dist_km / max(speed_kmh, 15.0)) * 60.0), 1)


def _format_osm_address(tags: Dict[str, Any], fallback_lat: float, fallback_lon: float) -> str:
    parts = [
        tags.get("addr:street"),
        tags.get("addr:suburb") or tags.get("addr:locality"),
        tags.get("addr:city") or tags.get("addr:district") or tags.get("addr:town"),
        tags.get("addr:state"),
    ]
    cleaned = [p.strip() for p in parts if isinstance(p, str) and p.strip()]
    if cleaned:
        return ", ".join(cleaned)
    return f"OpenStreetMap Verified ({fallback_lat:.4f}, {fallback_lon:.4f})"


def _default_supplies_for_amenity(amenity: str) -> Tuple[str, str, str, float]:
    """Return (unit_type, capabilities, supplies_payload, speed_kmh) for an OSM facility."""
    if amenity == "fire_station":
        return (
            "Fire Tender & Rescue Unit",
            "fire,burns,smoke,flames,explosion,chemical,blaze,trapped,collapse,general",
            "3000L Water Tank, Foam Extinguishers, Hydraulic Cutters, Rescue Ladder, Fire Blankets",
            42.0,
        )
    if amenity == "hospital":
        return (
            "Emergency Trauma Ambulance",
            "medical,trauma,cardiac,respiratory,critical,first-aid,injuries,hospital,ambulance,general",
            "Oxygen Cylinders, AED Defibrillator, Trauma Bandages, IV Fluid Packs, Stretcher",
            48.0,
        )
    if amenity == "police":
        return (
            "Rapid Response Rescue Patrol",
            "general,flood,fire,earthquake,collapse,trapped,evacuation,medical,relief,security",
            "First Aid Kit, Tow Ropes, Megaphone, Flashlights, Rescue Stretcher, Radio",
            45.0,
        )
    return (
        "Emergency Relief Support Unit",
        "food,water,ration,blanket,shelter,relief,supplies,general",
        "Drinking Water, Food Rations, Thermal Blankets, First Aid Kits, Tarpaulins",
        38.0,
    )


def _query_overpass(lat: float, lon: float, radius_km: int = 20, timeout_sec: float = 5.0) -> Dict[str, List[Dict[str, Any]]]:
    """Fetch real nearby fire stations, hospitals, police stations, and shelters via OSM Overpass API."""
    cache_key = (round(lat, 2), round(lon, 2), radius_km)
    now = time.time()
    cached = _OSM_CACHE.get(cache_key)
    if cached and (now - cached[0]) < _CACHE_TTL_SECONDS:
        return cached[1]

    radius_m = int(radius_km * 1000)
    query = f"""
    [out:json][timeout:5];
    (
      node["amenity"="fire_station"](around:{radius_m},{lat},{lon});
      way["amenity"="fire_station"](around:{radius_m},{lat},{lon});
      node["amenity"="hospital"](around:{radius_m},{lat},{lon});
      way["amenity"="hospital"](around:{radius_m},{lat},{lon});
      node["amenity"="police"](around:{radius_m},{lat},{lon});
      way["amenity"="police"](around:{radius_m},{lat},{lon});
      node["amenity"~"^(community_centre|social_facility)$"](around:{radius_m},{lat},{lon});
    );
    out center 40;
    """.strip()

    empty_result: Dict[str, List[Dict[str, Any]]] = {
        "stations": [],
        "hospitals": [],
        "shelters": [],
    }

    encoded = urllib.parse.urlencode({"data": query}).encode("utf-8")
    raw_data = None
    for endpoint in OVERPASS_ENDPOINTS:
        try:
            req = urllib.request.Request(
                endpoint,
                data=encoded,
                headers={"User-Agent": "LifeLine-Disaster-Response/2.0 (emergency-dispatch)"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
                if resp.status == 200:
                    raw_data = json.loads(resp.read().decode("utf-8"))
                    break
        except Exception as exc:
            logger.debug(f"Overpass lookup failed on {endpoint}: {exc}")
            continue

    if not raw_data or "elements" not in raw_data:
        # Cache empty briefly? Keep uncached so next online retry succeeds.
        return empty_result

    stations: List[Dict[str, Any]] = []
    hospitals: List[Dict[str, Any]] = []
    shelters: List[Dict[str, Any]] = []

    for el in raw_data.get("elements", []):
        tags = el.get("tags") or {}
        amenity = tags.get("amenity", "")
        el_lat = el.get("lat") if "lat" in el else (el.get("center") or {}).get("lat")
        el_lon = el.get("lon") if "lon" in el else (el.get("center") or {}).get("lon")
        if el_lat is None or el_lon is None:
            continue

        name = (tags.get("name") or tags.get("name:en") or "").strip()
        if not name:
            continue

        dist = round(haversine_km(lat, lon, float(el_lat), float(el_lon)), 2)
        phone = (tags.get("phone") or tags.get("contact:phone") or tags.get("emergency:phone") or "112 (Emergency)").strip()
        address = _format_osm_address(tags, float(el_lat), float(el_lon))
        osm_id = f"{el.get('type', 'n')}{el.get('id', '')}"

        item = {
            "osm_id": osm_id,
            "name": name,
            "amenity": amenity,
            "latitude": float(el_lat),
            "longitude": float(el_lon),
            "address": address,
            "contact_number": phone,
            "distance_km": dist,
            "eta_minutes": _estimate_eta_min(dist),
            "source": "OpenStreetMap Live",
        }

        if amenity == "hospital":
            hospitals.append(item)
        elif amenity in ("fire_station", "police"):
            stations.append(item)
        elif amenity in ("community_centre", "social_facility"):
            shelters.append(item)

    stations.sort(key=lambda x: x["distance_km"])
    hospitals.sort(key=lambda x: x["distance_km"])
    shelters.sort(key=lambda x: x["distance_km"])

    result = {
        "stations": stations[:12],
        "hospitals": hospitals[:10],
        "shelters": shelters[:8],
    }
    _OSM_CACHE[cache_key] = (now, result)
    return result


def fetch_live_nearby_osm(lat: float, lon: float, allow_live: bool = True) -> Dict[str, List[Dict[str, Any]]]:
    """Expanding-radius live lookup (15 km -> 40 km -> 100 km) with graceful offline fallback."""
    if not allow_live:
        return {"stations": [], "hospitals": [], "shelters": []}

    combined: Dict[str, List[Dict[str, Any]]] = {"stations": [], "hospitals": [], "shelters": []}
    for radius_km in (15, 45):
        res = _query_overpass(lat, lon, radius_km=radius_km, timeout_sec=5.0)
        for key in ("stations", "hospitals", "shelters"):
            if not combined[key] and res.get(key):
                combined[key] = res[key]
        if combined["stations"] and combined["hospitals"]:
            break
    return combined


def _code_safe(raw: str, max_len: int = 24) -> str:
    return "".join(ch for ch in raw.upper() if ch.isalnum())[:max_len]


def ensure_local_resources_for_location(
    lat: float,
    lon: float,
    db: Session,
    max_acceptable_km: float = 25.0,
    allow_live: bool = True,
) -> int:
    """
    If no available DB unit exists within `max_acceptable_km` of (lat, lon), query live
    OpenStreetMap Overpass for real nearby fire stations / police / hospitals and register
    dispatchable local stations & units into the DB. Returns number of newly added units.
    """
    avail_units = db.query(Unit).filter(Unit.status == "AVAILABLE").all()
    nearest_db_km = min(
        (haversine_km(lat, lon, u.latitude, u.longitude) for u in avail_units),
        default=float("inf"),
    )
    if nearest_db_km <= max_acceptable_km:
        return 0

    osm_data = fetch_live_nearby_osm(lat, lon, allow_live=allow_live)
    added = 0

    # Register closest real fire stations, police stations, and up to 2 hospitals as local responders
    candidates: List[Dict[str, Any]] = []
    candidates.extend(osm_data.get("stations", [])[:4])
    candidates.extend(osm_data.get("hospitals", [])[:2])

    for cand in candidates:
        suffix = _code_safe(cand["osm_id"], 18)
        st_code = f"OSM-{suffix}"
        u_code = f"OSM-UNIT-{suffix}"
        amenity = cand.get("amenity", "police")
        u_type, caps, supplies, speed = _default_supplies_for_amenity(amenity)

        st_type = (
            "Fire & Rescue Station" if amenity == "fire_station"
            else "Hospital & Trauma EMS" if amenity == "hospital"
            else "Police & Rapid Rescue Post"
        )

        existing_st = db.query(EmergencyStation).filter(EmergencyStation.station_code == st_code).first()
        if not existing_st:
            db.add(EmergencyStation(
                station_code=st_code,
                name=cand["name"][:148],
                station_type=st_type,
                address=cand["address"][:250],
                contact_number=cand["contact_number"][:48],
                latitude=cand["latitude"],
                longitude=cand["longitude"],
                stockpile_supplies=supplies,
                status="ACTIVE",
            ))

        existing_u = db.query(Unit).filter(Unit.unit_code == u_code).first()
        if not existing_u:
            db.add(Unit(
                unit_code=u_code,
                station_code=st_code,
                station_name=cand["name"][:148],
                type=u_type,
                capabilities=caps,
                supplies_payload=supplies,
                capacity=6 if amenity == "fire_station" else 4,
                speed_kmh=speed,
                latitude=cand["latitude"],
                longitude=cand["longitude"],
                status="AVAILABLE",
            ))
            added += 1

    # Also register closest real hospitals into hospitals table if none close
    existing_hosp = db.query(Hospital).all()
    nearest_h_km = min(
        (haversine_km(lat, lon, h.latitude, h.longitude) for h in existing_hosp),
        default=float("inf"),
    )
    if nearest_h_km > max_acceptable_km:
        for h_cand in osm_data.get("hospitals", [])[:3]:
            dup = any(
                haversine_km(h.latitude, h.longitude, h_cand["latitude"], h_cand["longitude"]) < 0.3
                for h in existing_hosp
            )
            if not dup:
                new_h = Hospital(
                    name=h_cand["name"][:148],
                    latitude=h_cand["latitude"],
                    longitude=h_cand["longitude"],
                    address=h_cand["address"][:250],
                    phone=h_cand["contact_number"][:20],
                    total_beds=150,
                    available_beds=32,
                    icu_total=18,
                    icu_available=5,
                    trauma_level=2,
                    has_burn_unit=False,
                    status="operational",
                )
                db.add(new_h)
                existing_hosp.append(new_h)

    if added > 0:
        db.commit()
    return added


def _dedupe_by_proximity_and_name(items: List[Dict[str, Any]], dist_thresh_km: float = 0.2) -> List[Dict[str, Any]]:
    kept: List[Dict[str, Any]] = []
    for item in sorted(items, key=lambda x: x["distance_km"]):
        norm_name = "".join(ch for ch in item["name"].lower() if ch.isalnum())
        is_dup = False
        for k in kept:
            k_name = "".join(ch for ch in k["name"].lower() if ch.isalnum())
            if norm_name == k_name or (
                haversine_km(item["latitude"], item["longitude"], k["latitude"], k["longitude"]) < dist_thresh_km
                and item.get("category_group") == k.get("category_group")
            ):
                is_dup = True
                break
        if not is_dup:
            kept.append(item)
    return kept


def find_nearest_resources(
    lat: float,
    lon: float,
    db: Session,
    limit_per_group: int = 5,
    allow_live: bool = True,
    assigned_unit_code: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Returns strictly distance-sorted nearest rescue stations/units, hospitals, and shelters
    combining registered DB assets and (optionally) live OpenStreetMap Overpass discoveries.
    """
    db_units = db.query(Unit).all()
    db_stations = {s.station_code: s for s in db.query(EmergencyStation).all()}
    db_hospitals = db.query(Hospital).all()
    db_shelters = db.query(Shelter).all()

    station_items: List[Dict[str, Any]] = []
    for u in db_units:
        st = db_stations.get(u.station_code)
        dist = round(haversine_km(lat, lon, u.latitude, u.longitude), 2)
        speed = u.speed_kmh or 40.0
        source = "OpenStreetMap Live" if (u.station_code or "").startswith("OSM-") else "Registered Depot"
        station_items.append({
            "name": u.station_name or (st.name if st else u.unit_code),
            "code": u.unit_code,
            "station_code": u.station_code,
            "type": u.type,
            "category_group": "station",
            "status": u.status,
            "is_assigned": bool(assigned_unit_code and u.unit_code == assigned_unit_code),
            "address": st.address if st else "Emergency Response Depot",
            "contact_number": st.contact_number if st else "112",
            "supplies": u.supplies_payload,
            "latitude": u.latitude,
            "longitude": u.longitude,
            "distance_km": dist,
            "eta_minutes": _estimate_eta_min(dist, speed),
            "source": source,
        })

    hospital_items: List[Dict[str, Any]] = []
    for h in db_hospitals:
        dist = round(haversine_km(lat, lon, h.latitude, h.longitude), 2)
        hospital_items.append({
            "name": h.name,
            "code": f"HOSP-{h.id}",
            "type": f"Trauma Level {h.trauma_level} Hospital",
            "category_group": "hospital",
            "status": f"{h.available_beds} beds • {h.icu_available} ICU",
            "available_beds": h.available_beds,
            "icu_available": h.icu_available,
            "address": h.address or "Emergency Trauma Center",
            "contact_number": h.phone or "108",
            "latitude": h.latitude,
            "longitude": h.longitude,
            "distance_km": dist,
            "eta_minutes": _estimate_eta_min(dist, 45.0),
            "source": "Registered Hospital",
        })

    shelter_items: List[Dict[str, Any]] = []
    for s in db_shelters:
        dist = round(haversine_km(lat, lon, s.latitude, s.longitude), 2)
        avail = max(0, (s.total_capacity or 0) - (s.occupied_beds or 0))
        shelter_items.append({
            "name": s.name,
            "code": s.shelter_code,
            "type": "Relief Shelter Camp",
            "category_group": "shelter",
            "status": f"{avail} beds free",
            "address": f"{s.total_capacity} total capacity",
            "contact_number": "1070 (Disaster Helpline)",
            "latitude": s.latitude,
            "longitude": s.longitude,
            "distance_km": dist,
            "eta_minutes": _estimate_eta_min(dist, 35.0),
            "source": "Registered Shelter",
        })

    # Enrich with live OSM discoveries when local DB coverage is sparse or live lookup requested
    nearest_st_km = min((x["distance_km"] for x in station_items), default=float("inf"))
    nearest_h_km = min((x["distance_km"] for x in hospital_items), default=float("inf"))
    if allow_live and (nearest_st_km > 20.0 or nearest_h_km > 20.0):
        osm = fetch_live_nearby_osm(lat, lon, allow_live=True)
        for s in osm.get("stations", []):
            station_items.append({
                "name": s["name"],
                "code": s["osm_id"],
                "station_code": f"OSM-{_code_safe(s['osm_id'], 18)}",
                "type": "Fire Station" if s["amenity"] == "fire_station" else "Police / Rescue Post",
                "category_group": "station",
                "status": "LIVE NEARBY",
                "is_assigned": False,
                "address": s["address"],
                "contact_number": s["contact_number"],
                "supplies": _default_supplies_for_amenity(s["amenity"])[2],
                "latitude": s["latitude"],
                "longitude": s["longitude"],
                "distance_km": s["distance_km"],
                "eta_minutes": s["eta_minutes"],
                "source": "OpenStreetMap Live",
            })
        for h in osm.get("hospitals", []):
            hospital_items.append({
                "name": h["name"],
                "code": h["osm_id"],
                "type": "Hospital / Medical Center",
                "category_group": "hospital",
                "status": "LIVE NEARBY",
                "address": h["address"],
                "contact_number": h["contact_number"],
                "latitude": h["latitude"],
                "longitude": h["longitude"],
                "distance_km": h["distance_km"],
                "eta_minutes": h["eta_minutes"],
                "source": "OpenStreetMap Live",
            })
        for sh in osm.get("shelters", []):
            shelter_items.append({
                "name": sh["name"],
                "code": sh["osm_id"],
                "type": "Community Shelter / Relief Point",
                "category_group": "shelter",
                "status": "LIVE NEARBY",
                "address": sh["address"],
                "contact_number": sh["contact_number"],
                "latitude": sh["latitude"],
                "longitude": sh["longitude"],
                "distance_km": sh["distance_km"],
                "eta_minutes": sh["eta_minutes"],
                "source": "OpenStreetMap Live",
            })

    stations_sorted = _dedupe_by_proximity_and_name(station_items)[:limit_per_group]
    hospitals_sorted = _dedupe_by_proximity_and_name(hospital_items)[:limit_per_group]
    shelters_sorted = _dedupe_by_proximity_and_name(shelter_items)[:limit_per_group]

    return {
        "incident_coords": {"latitude": lat, "longitude": lon},
        "nearest_stations": stations_sorted,
        "nearest_hospitals": hospitals_sorted,
        "nearest_shelters": shelters_sorted,
        "closest_station_km": stations_sorted[0]["distance_km"] if stations_sorted else None,
        "closest_hospital_km": hospitals_sorted[0]["distance_km"] if hospitals_sorted else None,
        "closest_shelter_km": shelters_sorted[0]["distance_km"] if shelters_sorted else None,
    }


def select_best_nearest_unit(
    lat: float,
    lon: float,
    available_units: List[Unit],
    corpus_text: str = "",
) -> Tuple[Optional[Unit], float, float, str]:
    """
    Strictly proximity-first unit selection with bounded capability preference.

    Prevents the old bug where `eff_time = time_mins / 11.0` could dispatch a matching
    unit 100+ km away over a local unit 5 km away.
    """
    if not available_units:
        return None, 0.0, 0.0, ""

    corpus_lower = (corpus_text or "").lower()
    candidates = []

    for u in available_units:
        dist_km = haversine_km(u.latitude, u.longitude, lat, lon)
        speed = max(float(u.speed_kmh or 35.0), 15.0)
        time_mins = (dist_km / speed) * 60.0

        cap_corpus = f"{u.capabilities or ''} {u.type or ''}".lower()
        is_match = False
        if any(w in corpus_lower for w in ["flood", "water", "drown", "submerged", "river", "boat"]) and any(w in cap_corpus for w in ["boat", "flood", "water"]):
            is_match = True
        elif any(w in corpus_lower for w in ["fire", "flame", "smoke", "burn", "explosion", "blaze"]) and any(w in cap_corpus for w in ["fire", "foam", "tender", "engine"]):
            is_match = True
        elif any(w in corpus_lower for w in ["medical", "injured", "casualty", "bleeding", "hospital", "ambulance", "trauma", "doctor"]) and any(w in cap_corpus for w in ["ambulance", "medic", "trauma", "als", "paramedic"]):
            is_match = True
        elif any(w in corpus_lower for w in ["earthquake", "collapse", "debris", "rubble", "trapped", "building"]) and any(w in cap_corpus for w in ["ndrf", "search", "extrication", "cutter", "radar"]):
            is_match = True
        elif any(w in corpus_lower for w in ["food", "ration", "hunger", "blanket", "relief", "shelter"]) and any(w in cap_corpus for w in ["relief", "truck", "supplies", "food"]):
            is_match = True

        # Bounded preference: specialized unit wins ties or modest detours (up to ~1.45x ETA),
        # NEVER overrides a dramatically closer rescue station!
        cap_factor = 1.45 if is_match else 1.0
        eff_time = time_mins / cap_factor
        candidates.append((dist_km, eff_time, time_mins, is_match, u))

    min_dist = min(c[0] for c in candidates)
    # Hard proximity guard: only compare units within 2.5x of nearest distance (or +10 km in cities)
    local_pool = [c for c in candidates if c[0] <= max(min_dist + 10.0, min_dist * 2.5)]
    if not local_pool:
        local_pool = candidates

    local_pool.sort(key=lambda c: (c[1], c[0]))
    dist_km, _, time_mins, is_match, chosen = local_pool[0]

    reason = "nearest specialized match" if is_match else "nearest available unit"
    rationale = (
        f"Proximity-first dispatch ({reason}): '{chosen.station_name}' ({dist_km:.2f} km away, "
        f"ETA {time_mins:.1f} mins) with supplies: {chosen.supplies_payload}."
    )
    return chosen, dist_km, time_mins, rationale
