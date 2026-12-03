import { apiClient } from './client';

export const operationsService = {
  listAlerts: () => apiClient.get('/alerts/traffic-alerts/').then((r) => r.data),
  listIncidents: () => apiClient.get('/alerts/incidents/').then((r) => r.data),
  listReports: () => apiClient.get('/reports/').then((r) => r.data),
};
