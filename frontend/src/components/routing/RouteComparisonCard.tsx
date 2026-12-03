import React from 'react';
import { StatusBadge } from '../common/UIPrimitives';

export const RouteComparisonCard: React.FC<{
  routeLabel: string;
  distanceKm: number;
  estMinutes: number;
  congestionLevel: string;
  riskExposure: string;
  reason: string;
  isPrimary?: boolean;
}> = ({ routeLabel, distanceKm, estMinutes, congestionLevel, riskExposure, reason, isPrimary }) => (
  <div className={`saas-card p-4 space-y-2 ${isPrimary ? 'border-teal-600 ring-1 ring-teal-600/20' : ''}`}>
    <div className="flex items-center justify-between">
      <span className="text-sm font-bold text-gray-900">{routeLabel}</span>
      <StatusBadge label={congestionLevel} />
    </div>
    <p className="text-xs text-gray-700">
      <strong>{distanceKm} km</strong> · Est. <strong>{estMinutes} min</strong> · Risk: <strong>{riskExposure}</strong>
    </p>
    <p className="text-xs text-gray-500">{reason}</p>
  </div>
);
