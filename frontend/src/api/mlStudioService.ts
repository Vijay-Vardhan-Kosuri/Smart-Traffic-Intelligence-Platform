import { apiClient } from './client';

export const mlStudioService = {
  listDatasets: () => apiClient.get('/datasets/').then((r) => r.data),
  listModelVersions: () => apiClient.get('/ml/versions/').then((r) => r.data),
  trainModel: (taskType: string, algorithm: string) =>
    apiClient.post('/ml/train/', { task_type: taskType, algorithm }).then((r) => r.data),
  approveActivate: (versionId: number) =>
    apiClient.post(`/ml/versions/${versionId}/approve_activate/`).then((r) => r.data),
};
