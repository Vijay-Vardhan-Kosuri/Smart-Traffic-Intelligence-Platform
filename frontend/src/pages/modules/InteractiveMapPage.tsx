import React, { useEffect, useState, useCallback } from 'react';
import { Layers, Map as MapIcon } from 'lucide-react';
import { apiClient, extractApiError } from '../../api/client';
import { useToast } from '../../context/ToastContext';
import { StatusBadge, LoadingState } from '../../components/common/UIPrimitives';
import { VijayawadaMap } from '../../components/maps/VijayawadaMap';
import type { MapSegmentFeature } from '../../types';

export const InteractiveMapPage: React.FC = () => {
  const { addToast } = useToast();
  const [mapData, setMapData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [selectedSeg, setSelectedSeg] = useState<MapSegmentFeature | null>(null);
  const [riskFilter, setRiskFilter] = useState('');
  const [severityFilter, setSeverityFilter] = useState('');
  const [layers, setLayers] = useState({
    congestion: true,
    hotspots: true,
    highRisk: false,
    incidents: true,
    predicted: false,
  });

  const loadMap = useCallback(async () => {
    setLoading(true);
    try {
      const params: Record<string, string> = {};
      if (riskFilter) params.risk_category = riskFilter;
      if (severityFilter) params.severity = severityFilter;
      const res = await apiClient.get('/geo/map-layers/', { params });
      setMapData(res.data);
    } catch (err) {
      addToast(extractApiError(err), 'error');
    } finally {
      setLoading(false);
    }
  }, [riskFilter, severityFilter, addToast]);

  useEffect(() => {
    loadMap();
  }, [loadMap]);

  if (loading && !mapData) return <LoadingState label="Loading OpenStreetMap geospatial layers..." />;

  const toggleLayer = (key: keyof typeof layers) =>
    setLayers((prev) => ({ ...prev, [key]: !prev[key] }));

  return (
    <div className="space-y-5">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-gray-900 flex items-center gap-2">
            <MapIcon className="w-5 h-5 text-teal-700" /> Interactive City Geospatial Map
          </h1>
          <p className="text-xs text-gray-500 mt-0.5">
            Toggle traffic congestion, DBSCAN accident hotspots, high-risk corridors, active incidents, and ML prediction layers.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-5">
        {/* Layer & Filter Panel */}
        <div className="saas-card p-4 space-y-4">
          <h2 className="text-sm font-bold text-gray-900 flex items-center gap-2">
            <Layers className="w-4 h-4 text-teal-700" /> Map Layers
          </h2>
          <div className="space-y-2 text-xs">
            {[
              ['congestion', 'Traffic Congestion Layer'],
              ['hotspots', 'Accident Hotspot Clusters'],
              ['highRisk', 'High-Risk Segment Highlight'],
              ['incidents', 'Active Traffic Incidents'],
              ['predicted', 'ML Predicted Congestion (Dashed)'],
            ].map(([key, label]) => (
              <label key={key} className="flex items-center gap-2 cursor-pointer text-gray-700">
                <input
                  type="checkbox"
                  checked={layers[key as keyof typeof layers]}
                  onChange={() => toggleLayer(key as keyof typeof layers)}
                  className="rounded border-gray-300 text-teal-700"
                />
                <span>{label}</span>
              </label>
            ))}
          </div>

          <div className="pt-3 border-t border-gray-200 space-y-3">
            <div>
              <label className="block text-[11px] font-medium text-gray-500 mb-1">Risk Filter</label>
              <select
                className="saas-input py-1.5 text-xs"
                value={riskFilter}
                onChange={(e) => setRiskFilter(e.target.value)}
              >
                <option value="">All Risk Categories</option>
                <option value="Critical">Critical</option>
                <option value="High">High</option>
                <option value="Moderate">Moderate</option>
                <option value="Low">Low</option>
              </select>
            </div>
            <div>
              <label className="block text-[11px] font-medium text-gray-500 mb-1">Accident Severity</label>
              <select
                className="saas-input py-1.5 text-xs"
                value={severityFilter}
                onChange={(e) => setSeverityFilter(e.target.value)}
              >
                <option value="">All Severities</option>
                <option value="Fatal">Fatal</option>
                <option value="Severe">Severe</option>
                <option value="Moderate">Moderate</option>
                <option value="Minor">Minor</option>
              </select>
            </div>
          </div>

          {selectedSeg && (
            <div className="pt-3 border-t border-gray-200 text-xs space-y-1.5">
              <p className="font-bold text-gray-900">{selectedSeg.name}</p>
              <p className="font-mono text-gray-500">{selectedSeg.code}</p>
              <div className="flex gap-1.5">
                <StatusBadge label={selectedSeg.congestion_category} />
                <StatusBadge label={selectedSeg.risk_category} />
              </div>
              <p>Avg Congestion: <strong>{selectedSeg.avg_congestion_pct}%</strong></p>
              <p>Avg Speed: <strong>{selectedSeg.avg_speed_kmph} km/h</strong></p>
              <p>Accidents Recorded: <strong>{selectedSeg.accident_count}</strong></p>
            </div>
          )}
        </div>

        {/* Full Map */}
        <div className="lg:col-span-3">
          <VijayawadaMap
            center={
              mapData?.city
                ? [mapData.city.center_lat, mapData.city.center_lng]
                : [16.5062, 80.648]
            }
            zoom={13}
            height="580px"
            segments={mapData?.segments || []}
            hotspots={mapData?.hotspots || []}
            incidents={mapData?.incidents || []}
            layers={layers}
            selectedSegmentId={selectedSeg?.id || null}
            onSelectSegment={(seg) => setSelectedSeg(seg)}
          />
        </div>
      </div>
    </div>
  );
};
