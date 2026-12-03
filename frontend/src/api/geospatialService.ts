import { apiClient } from './client';

export const geospatialService = {
  getCities: () => apiClient.get('/geo/cities/').then((r) => r.data),
  getLocations: () => apiClient.get('/geo/locations/').then((r) => r.data),
  getSegments: (cityId?: string) =>
    apiClient.get('/geo/segments/', { params: cityId ? { city: cityId } : {} }).then((r) => r.data),
  getMapLayers: (params?: Record<string, string>) =>
    apiClient.get('/geo/map-layers/', { params }).then((r) => r.data),
};
