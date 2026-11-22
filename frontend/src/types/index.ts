export type Role = 'commander' | 'citizen' | 'rescuer' | 'hospital' | 'volunteer' | 'evaluation';

export type PriorityLevel = 1 | 2 | 3 | 4 | 5;

export type DisasterType = 
  | 'flood'
  | 'fire'
  | 'earthquake'
  | 'building_collapse'
  | 'landslide'
  | 'medical_emergency'
  | 'general_emergency';

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: Role;
  phone?: string;
}

export interface Report {
  id: number;
  ticket_id: string;
  description: string;
  transcribed_text?: string;
  disaster_type?: string;
  photo_url?: string;
  audio_url?: string;
  latitude: number;
  longitude: number;
  address?: string;
  victims_count: number;
  trapped_count: number;
  has_injuries: boolean;
  accessibility_status: 'open' | 'partially_blocked' | 'cut_off';
  channel: 'web' | 'offline_sync' | 'sms';
  is_verified: boolean;
  verification_confidence: number;
  is_duplicate: boolean;
  duplicate_similarity_score: number;
  status: string;
  incident_id?: number;
  created_at: string;
  ai_metadata?: string;
}

export interface Incident {
  id: number;
  title: string;
  disaster_type: DisasterType;
  priority_level: PriorityLevel;
  status: 'verifying' | 'verified' | 'dispatched' | 'resolved';
  latitude: number;
  longitude: number;
  address?: string;
  total_victims: number;
  trapped_count: number;
  medical_urgency: number;
  severity_score: number;
  confidence_score: number;
  hazard_radius_meters: number;
  reports_count?: number;
  created_at: string;
  updated_at: string;
  ai_analysis_json?: string;
}

export interface Hospital {
  id: number;
  name: string;
  latitude: number;
  longitude: number;
  address?: string;
  phone?: string;
  total_beds: number;
  available_beds: number;
  icu_total: number;
  icu_available: number;
  trauma_level: number;
  has_burn_unit: boolean;
  status: 'operational' | 'overwhelmed' | 'closed';
}

export interface RescueTeam {
  id: number;
  name: string;
  team_type: string;
  latitude: number;
  longitude: number;
  personnel_count: number;
  equipment: string;
  contact_phone?: string;
  status: 'available' | 'en_route' | 'on_scene' | 'returning';
}

export interface DispatchMission {
  id: number;
  incident_id: number;
  rescue_team_id: number;
  hospital_id?: number;
  status: 'dispatched' | 'en_route' | 'on_scene' | 'completed';
  distance_km: number;
  estimated_time_min: number;
  safe_route_geojson?: string;
  dispatched_at: string;
  completed_at?: string;
  incident?: Incident;
  rescue_team?: RescueTeam;
  hospital?: Hospital;
}

export interface VolunteerTask {
  id: number;
  title: string;
  description: string;
  disaster_type: string;
  latitude: number;
  longitude: number;
  required_volunteers: number;
  assigned_volunteers: number;
  status: 'open' | 'in_progress' | 'completed';
  created_at: string;
}
