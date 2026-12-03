import { apiClient } from './client';

export const predictionsService = {
  predictCongestion: (payload: Record<string, unknown>) =>
    apiClient.post('/predictions/congestion/', payload).then((r) => r.data),
  predictAccidentRisk: (payload: Record<string, unknown>) =>
    apiClient.post('/predictions/accident-risk/', payload).then((r) => r.data),
  getPeakForecast: (params: Record<string, string>) =>
    apiClient.get('/predictions/peak-forecast/', { params }).then((r) => r.data),
};
