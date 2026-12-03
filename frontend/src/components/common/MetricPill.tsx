import React from 'react';

export const MetricPill: React.FC<{ label: string; value: string | number }> = ({
  label,
  value,
}) => (
  <div className="p-3 rounded-lg bg-[#F7F7F5] border border-gray-200">
    <p className="text-[11px] font-medium text-gray-500">{label}</p>
    <p className="text-base font-bold text-gray-900 mt-0.5 tabular-nums">{value}</p>
  </div>
);
