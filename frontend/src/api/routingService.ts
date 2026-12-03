import { apiClient } from './client';

export const routingService = {
  recommend: (originId: number, destinationId: number, criteria: string) =>
    apiClient
      .post('/routing/recommend/', {
        origin_id: originId,
        destination_id: destinationId,
        criteria,
      })
      .then((r) => r.data),
};
