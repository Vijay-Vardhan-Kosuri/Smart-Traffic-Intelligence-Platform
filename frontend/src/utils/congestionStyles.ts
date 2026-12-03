export function getCongestionHex(category: string): string {
  switch (category) {
    case 'Severe':
      return '#DC2626';
    case 'High':
      return '#EA580C';
    case 'Moderate':
      return '#D97706';
    default:
      return '#059669';
  }
}
