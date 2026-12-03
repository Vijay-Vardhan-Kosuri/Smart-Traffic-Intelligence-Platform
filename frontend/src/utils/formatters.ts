export function formatIstDateTime(isoString?: string | null): string {
  if (!isoString) return '--';
  return new Date(isoString).toLocaleString('en-IN', { timeZone: 'Asia/Kolkata' });
}

export function formatDistanceKm(km?: number | null): string {
  return km !== undefined && km !== null ? `${km.toFixed(2)} km` : '--';
}

export function formatSpeedKmph(speed?: number | null): string {
  return speed !== undefined && speed !== null ? `${speed.toFixed(1)} km/h` : '--';
}
