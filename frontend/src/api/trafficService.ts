import { apiClient } from './client';

export const trafficService = {
  searchCorridor: (params: Record<string, string>) =>
    apiClient.get('/traffic/search/', { params }).then((r) => r.data),
  autocomplete: (q: string) =>
    apiClient.get('/traffic/autocomplete/', { params: { q } }).then((r) => r.data),
  dashboardOverview: (params?: Record<string, string>) =>
    apiClient.get('/dashboard/overview/', { params }).then((r) => r.data),
};
