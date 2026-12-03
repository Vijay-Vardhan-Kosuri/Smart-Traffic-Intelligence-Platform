import { useState, useCallback } from 'react';
import { extractApiError } from '../api/client';

export function useAsyncAction() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const run = useCallback(async <T>(fn: () => Promise<T>): Promise<T | null> => {
    setLoading(true);
    setError(null);
    try {
      return await fn();
    } catch (err) {
      setError(extractApiError(err));
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  return { loading, error, run };
}
