export type RoleSlug =
  | 'super_admin'
  | 'traffic_control_admin'
  | 'traffic_operations_officer'
  | 'road_safety_analyst'
  | 'data_scientist'
  | 'public_user';

export interface User {
  id: number;
  username: string;
  email: string;
  full_name: string;
  role: number | null;
  role_name: string;
  role_slug: RoleSlug;
  phone: string;
  department: string;
  assigned_zone: string;
  is_active: boolean;
  last_login: string | null;
  last_login_ip: string | null;
  created_at: string;
  permissions: string[];
}

export interface City {
  id: number;
  name: string;
  state: string;
  country: string;
  center_lat: number;
  center_lng: number;
  default_zoom: number;
  boundary_geojson: Record<string, unknown>;
  population_est: number | null;
  is_primary: boolean;
  is_active: boolean;
  segment_count?: number;
  location_count?: number;
}

export interface LocationNode {
  id: number;
  city: number;
  city_name: string;
  name: string;
  locality_type: string;
  latitude: number;
  longitude: number;
  zone_name: string;
  description: string;
  is_popular_search: boolean;
}

export interface RoadSegment {
  id: number;
  city: number;
  city_name?: string;
  code: string;
  name: string;
  road_type: string;
  start_location: number | null;
  end_location: number | null;
  start_lat: number;
  start_lng: number;
  end_lat: number;
  end_lng: number;
  geometry_coords: [number, number][];
  length_km: number;
  lanes: number;
  capacity_veh_per_hr: number;
  speed_limit_kmph: number;
  has_signal: boolean;
  junction_type: string;
  lighting_quality: string;
  road_surface_condition: string;
  zone_name: string;
  data_source_type: string;
  source_name: string;
}

export interface MapSegmentFeature {
  id: number;
  code: string;
  name: string;
  road_type: string;
  zone_name: string;
  length_km: number;
  lanes: number;
  speed_limit_kmph: number;
  geometry_coords: [number, number][];
  avg_congestion_pct: number;
  congestion_category: 'Low' | 'Moderate' | 'High' | 'Severe';
  avg_speed_kmph: number;
  avg_volume: number;
  accident_count: number;
  risk_score: number;
  risk_category: 'Low' | 'Moderate' | 'High' | 'Critical';
  predicted_congestion_pct: number | null;
  predicted_category: string | null;
  data_source_type: string;
}

export interface AccidentHotspot {
  id: number;
  name: string;
  algorithm: 'DBSCAN' | 'KMEANS';
  center_lat: number;
  center_lng: number;
  radius_meters: number;
  accident_count: number;
  fatal_count: number;
  severe_count: number;
  risk_score: number;
  risk_category: 'Low' | 'Moderate' | 'High' | 'Critical';
  dominant_accident_type: string;
  polygon_geojson?: Record<string, unknown>;
}

export interface Incident {
  id: number;
  city: number;
  city_name?: string;
  road_segment: number | null;
  road_segment_name?: string;
  location: number | null;
  location_name?: string;
  title: string;
  description: string;
  incident_type: string;
  priority: 'low' | 'medium' | 'high' | 'critical';
  status: 'reported' | 'acknowledged' | 'in_progress' | 'resolved' | 'dismissed';
  latitude: number | null;
  longitude: number | null;
  reported_by_name?: string;
  is_public_report: boolean;
  assigned_to: number | null;
  assigned_to_name?: string;
  operational_notes: string;
  created_at: string;
  updated_at: string;
}
