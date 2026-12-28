import math
import heapq
import json
import logging
from typing import Dict, Any, List, Optional, Tuple
import networkx as nx
from backend.app.ai.duplicate_detector import haversine_distance_km

logger = logging.getLogger("lifeline.safe_routing")

class SafeRoutingEngine:
    """Geospatial dispatch and hazard-avoiding routing engine.
    Complexity: O(n log n + E log V) for n candidate units, V road nodes, E road edges.
    """

    def __init__(self):
        self.graph = nx.DiGraph()
        self.grid_center = (28.67, 77.45)
        self.grid_step = 0.015
        self.grid_size = 9
        self._build_road_network_grid(*self.grid_center, grid_size=self.grid_size, step=self.grid_step)

    def _build_road_network_grid(self, center_lat=28.67, center_lon=77.45, grid_size=9, step=0.015):
        """Build synthetic topological road network grid centered on any disaster region."""
        self.graph.clear()
        self.grid_center = (center_lat, center_lon)
        self.grid_step = step
        self.grid_size = grid_size
        
        nodes = {}
        idx = 0
        half = grid_size // 2
        for r in range(-half, half + 1):
            for c in range(-half, half + 1):
                lat = center_lat + r * step
                lon = center_lon + c * step
                node_id = f"N_{r+half}_{c+half}"
                self.graph.add_node(node_id, lat=lat, lon=lon)
                nodes[(r, c)] = node_id
                idx += 1

        # Connect grid edges with bidirectional road segments
        for (r, c), u in nodes.items():
            for dr, dc in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
                nr, nc = r + dr, c + dc
                if (nr, nc) in nodes:
                    v = nodes[(nr, nc)]
                    u_data = self.graph.nodes[u]
                    v_data = self.graph.nodes[v]
                    dist = haversine_distance_km(u_data["lat"], u_data["lon"], v_data["lat"], v_data["lon"])
                    # base travel time in minutes assuming average emergency vehicle speed 45 km/h
                    base_time = (dist / 45.0) * 60.0
                    self.graph.add_edge(u, v, weight=base_time, distance_km=dist, hazard_penalty=1.0)

    def find_nearest_node(self, lat: float, lon: float) -> str:
        """Find the closest road network node to coordinates."""
        closest_node = None
        min_dist = float("inf")
        for node, data in self.graph.nodes(data=True):
            d = haversine_distance_km(lat, lon, data["lat"], data["lon"])
            if d < min_dist:
                min_dist = d
                closest_node = node
        return closest_node

    def _ensure_grid_covers(self, start_lat: float, start_lon: float, end_lat: float, end_lon: float):
        """Dynamically rebuild the local 9x9 road grid centered on the actual dispatch region."""
        mid_lat = (start_lat + end_lat) / 2.0
        mid_lon = (start_lon + end_lon) / 2.0
        span_km = haversine_distance_km(start_lat, start_lon, end_lat, end_lon)
        dist_from_center = haversine_distance_km(mid_lat, mid_lon, self.grid_center[0], self.grid_center[1])
        half_coverage_km = (self.grid_size // 2) * self.grid_step * 111.0
        if dist_from_center > max(12.0, half_coverage_km) or span_km > max(12.0, half_coverage_km * 1.4):
            # Choose grid step so the 9x9 graph comfortably spans both unit and incident
            desired_half_deg = max(0.06, (span_km * 0.8) / 111.0)
            step = min(0.25, max(0.015, desired_half_deg / 4.0))
            self._build_road_network_grid(center_lat=mid_lat, center_lon=mid_lon, grid_size=9, step=step)

    def calculate_safe_route(
        self,
        start_lat: float,
        start_lon: float,
        end_lat: float,
        end_lon: float,
        hazard_zones: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """Compute Dijkstra shortest path on graph with penalty weights on edges intersecting hazards.
        Graph search complexity: O(E log V).
        """
        hazard_zones = hazard_zones or []
        self._ensure_grid_covers(start_lat, start_lon, end_lat, end_lon)
        start_node = self.find_nearest_node(start_lat, start_lon)
        end_node = self.find_nearest_node(end_lat, end_lon)

        # Temporary copy of edge weights with hazard penalties
        def edge_weight(u, v, d):
            base_w = d["weight"]
            u_lat, u_lon = self.graph.nodes[u]["lat"], self.graph.nodes[u]["lon"]
            v_lat, v_lon = self.graph.nodes[v]["lat"], self.graph.nodes[v]["lon"]
            
            # Check proximity to any active disaster hazard perimeter
            penalty = 1.0
            for hz in hazard_zones:
                h_lat = hz.get("lat", 0.0)
                h_lon = hz.get("lon", 0.0)
                radius_km = hz.get("radius_meters", 300) / 1000.0
                d_u = haversine_distance_km(u_lat, u_lon, h_lat, h_lon)
                d_v = haversine_distance_km(v_lat, v_lon, h_lat, h_lon)
                if min(d_u, d_v) < radius_km:
                    penalty += 50.0  # Heavy penalty to steer route safely around the hazard
            
            return base_w * penalty

        try:
            path_nodes = nx.dijkstra_path(self.graph, start_node, end_node, weight=edge_weight)
        except Exception:
            # Fallback direct path
            path_nodes = [start_node, end_node]

        # Construct GeoJSON coordinates Linestring
        coords = [[start_lon, start_lat]]
        total_dist_km = 0.0
        total_time_min = 0.0

        for i in range(len(path_nodes)):
            n_data = self.graph.nodes[path_nodes[i]]
            coords.append([n_data["lon"], n_data["lat"]])
            if i > 0:
                prev_n = path_nodes[i - 1]
                edge_d = self.graph.get_edge_data(prev_n, path_nodes[i], {"distance_km": 0.5, "weight": 1.0})
                total_dist_km += edge_d.get("distance_km", 0.5)
                total_time_min += edge_d.get("weight", 1.0)

        coords.append([end_lon, end_lat])
        direct_gap = haversine_distance_km(coords[-2][1], coords[-2][0], end_lat, end_lon)
        total_dist_km += direct_gap
        total_time_min += (direct_gap / 40.0) * 60.0

        geojson_feature = {
            "type": "Feature",
            "geometry": {
                "type": "LineString",
                "coordinates": coords
            },
            "properties": {
                "distance_km": round(total_dist_km, 2),
                "eta_minutes": round(max(3.0, total_time_min), 1),
                "hazard_avoidance_applied": len(hazard_zones) > 0,
                "node_count": len(path_nodes)
            }
        }

        return {
            "geojson": geojson_feature,
            "distance_km": round(total_dist_km, 2),
            "eta_minutes": round(max(3.0, total_time_min), 1)
        }

    def recommend_dispatch(
        self,
        incident_lat: float,
        incident_lon: float,
        disaster_type: str,
        priority_level: int,
        available_teams: List[Dict[str, Any]],
        available_hospitals: List[Dict[str, Any]],
        hazard_zones: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """Dispatch optimization selecting nearest specialized team and capacity-aware hospital.
        Complexity: O(n log n) sorting/filtering candidate units + O(E log V) safe path routing.
        """
        # 1. Select nearest matching rescue team
        type_preference = {
            "flood": ["flood_rescue", "general"],
            "fire": ["fire_fighting", "general"],
            "earthquake": ["usar_collapse", "medical_ems", "general"],
            "building_collapse": ["usar_collapse", "fire_fighting", "general"],
            "medical_emergency": ["medical_ems", "general"]
        }.get(disaster_type.lower(), ["general"])

        scored_teams = []
        for t in available_teams:
            d_km = haversine_distance_km(incident_lat, incident_lon, t["latitude"], t["longitude"])
            type_bonus = 0.0 if t.get("team_type") in type_preference else 15.0
            # score: lower is better
            score = d_km + type_bonus
            scored_teams.append((score, d_km, t))

        scored_teams.sort(key=lambda x: x[0])  # O(n log n)
        best_team = scored_teams[0][2] if scored_teams else None

        # 2. Select best hospital considering capacity, trauma level, and distance
        scored_hospitals = []
        for h in available_hospitals:
            d_km = haversine_distance_km(incident_lat, incident_lon, h["latitude"], h["longitude"])
            avail_beds = h.get("available_beds", 0)
            avail_icu = h.get("icu_available", 0)
            
            # Penalize full or overwhelmed hospitals
            if avail_beds <= 0:
                capacity_penalty = 50.0
            else:
                capacity_penalty = max(0.0, 10.0 - avail_beds)

            if priority_level >= 4 and avail_icu <= 0:
                capacity_penalty += 30.0

            trauma_bonus = -5.0 if h.get("trauma_level") == 1 else 0.0
            score = d_km + capacity_penalty + trauma_bonus
            scored_hospitals.append((score, d_km, h))

        scored_hospitals.sort(key=lambda x: x[0])
        best_hospital = scored_hospitals[0][2] if scored_hospitals else None

        # 3. Calculate safe routes
        route_to_incident = None
        if best_team:
            route_to_incident = self.calculate_safe_route(
                best_team["latitude"], best_team["longitude"],
                incident_lat, incident_lon,
                hazard_zones
            )

        route_to_hospital = None
        if best_hospital:
            route_to_hospital = self.calculate_safe_route(
                incident_lat, incident_lon,
                best_hospital["latitude"], best_hospital["longitude"],
                hazard_zones
            )

        return {
            "selected_team": best_team,
            "selected_hospital": best_hospital,
            "route_to_incident": route_to_incident,
            "route_to_hospital": route_to_hospital,
            "total_eta_min": (
                (route_to_incident["eta_minutes"] if route_to_incident else 0) +
                (route_to_hospital["eta_minutes"] if route_to_hospital else 0)
            )
        }

safe_routing_engine = SafeRoutingEngine()
