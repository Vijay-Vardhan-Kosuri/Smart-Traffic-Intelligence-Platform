export function getRiskHex(category: string): string {
  switch (category) {
    case 'Critical':
      return '#B91C1C';
    case 'High':
      return '#EA580C';
    case 'Moderate':
      return '#D97706';
    default:
      return '#0D9488';
  }
}
