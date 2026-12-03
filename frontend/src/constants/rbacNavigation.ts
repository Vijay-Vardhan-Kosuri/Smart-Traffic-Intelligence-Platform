import type { RoleSlug } from '../types';

export const ROLE_LABELS: Record<RoleSlug, string> = {
  super_admin: 'Super Admin',
  traffic_control_admin: 'Traffic Control Administrator',
  traffic_operations_officer: 'Traffic Operations Officer',
  road_safety_analyst: 'Road Safety & Accident Analyst',
  data_scientist: 'Data Scientist / ML Engineer',
  public_user: 'Public User / Citizen',
};
