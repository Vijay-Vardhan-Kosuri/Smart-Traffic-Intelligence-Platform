import React from 'react';

export interface LayerVisibility {
  congestion: boolean;
  hotspots: boolean;
  highRisk: boolean;
  incidents: boolean;
  predicted: boolean;
}

export const LayerTogglePanel: React.FC<{
  layers: LayerVisibility;
  onToggle: (key: keyof LayerVisibility) => void;
}> = ({ layers, onToggle }) => (
  <div className="space-y-2 text-xs">
    {(
      [
        ['congestion', 'Traffic Congestion Layer'],
        ['hotspots', 'Accident Hotspot Clusters'],
        ['highRisk', 'High-Risk Segment Highlight'],
        ['incidents', 'Active Traffic Incidents'],
        ['predicted', 'ML Predicted Congestion'],
      ] as const
    ).map(([k, label]) => (
      <label key={k} className="flex items-center gap-2 cursor-pointer text-gray-700">
        <input type="checkbox" checked={layers[k]} onChange={() => onToggle(k)} />
        <span>{label}</span>
      </label>
    ))}
  </div>
);
