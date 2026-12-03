import React from 'react';

const ITEMS = [
  { label: 'Low (<35%)', color: '#059669' },
  { label: 'Moderate (35-58%)', color: '#D97706' },
  { label: 'High (58-78%)', color: '#EA580C' },
  { label: 'Severe / Critical (>=78%)', color: '#DC2626' },
];

export const MapLegend: React.FC = () => (
  <div className="flex flex-wrap items-center gap-3 text-[11px] text-gray-600">
    {ITEMS.map((i) => (
      <span key={i.label} className="inline-flex items-center gap-1.5">
        <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: i.color }} />
        {i.label}
      </span>
    ))}
  </div>
);
