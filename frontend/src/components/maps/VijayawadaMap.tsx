import React, { useEffect } from 'react';
import {
  MapContainer,
  TileLayer,
  Polyline,
  CircleMarker,
  Circle,
  Popup,
  useMap,
} from 'react-leaflet';
import type { AccidentHotspot, MapSegmentFeature } from '../../types';

interface RouteOverlay {
  label: string;
  color: string;
  dashed?: boolean;
  coords: [number, number][];
}

interface IncidentMarker {
  id: number;
  title: string;
  incident_type: string;
  priority: string;
  status: string;
  latitude: number;
  longitude: number;
  road_segment_name?: string;
}

interface MapLayersState {
  congestion: boolean;
  hotspots: boolean;
  highRisk: boolean;
  incidents: boolean;
  predicted: boolean;
}

const MapRecenter: React.FC<{ center: [number, number]; zoom: number }> = ({ center, zoom }) => {
  const map = useMap();
  useEffect(() => {
    map.setView(center, zoom);
  }, [center, zoom, map]);
  return null;
};

function congestionColor(cat: string): string {
  switch (cat) {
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

function riskColor(cat: string): string {
  switch (cat) {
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

export const VijayawadaMap: React.FC<{
  center?: [number, number];
  zoom?: number;
  height?: string;
  segments?: MapSegmentFeature[];
  hotspots?: AccidentHotspot[];
  incidents?: IncidentMarker[];
  routes?: RouteOverlay[];
  layers?: MapLayersState;
  selectedSegmentId?: number | null;
  onSelectSegment?: (seg: MapSegmentFeature) => void;
}> = ({
  center = [16.5062, 80.648],
  zoom = 13,
  height = '440px',
  segments = [],
  hotspots = [],
  incidents = [],
  routes = [],
  layers = {
    congestion: true,
    hotspots: true,
    highRisk: false,
    incidents: true,
    predicted: false,
  },
  selectedSegmentId = null,
  onSelectSegment,
}) => {
  return (
    <div
      style={{ height }}
      className="w-full rounded-xl overflow-hidden border border-gray-200 bg-gray-100 relative"
    >
      <MapContainer center={center} zoom={zoom} className="w-full h-full">
        <MapRecenter center={center} zoom={zoom} />
        <TileLayer
          attribution="&copy; OpenStreetMap contributors"
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        {/* Road segments (Congestion, High-Risk, or Predicted Congestion) */}
        {(layers.congestion || layers.highRisk || layers.predicted) &&
          segments.map((seg) => {
            if (!seg.geometry_coords?.length) return null;
            let color = congestionColor(seg.congestion_category);
            if (layers.highRisk && !layers.congestion) {
              color = riskColor(seg.risk_category);
            } else if (layers.predicted && seg.predicted_category) {
              color = congestionColor(seg.predicted_category);
            }
            const isSelected = selectedSegmentId === seg.id;
            return (
              <Polyline
                key={seg.id}
                positions={seg.geometry_coords}
                pathOptions={{
                  color,
                  weight: isSelected ? 8 : layers.highRisk && seg.risk_category === 'Critical' ? 6 : 5,
                  opacity: isSelected ? 1 : 0.85,
                  dashArray: layers.predicted ? '8 5' : undefined,
                }}
                eventHandlers={{
                  click: () => onSelectSegment && onSelectSegment(seg),
                }}
              >
                <Popup>
                  <div className="text-xs space-y-1 min-w-[200px]">
                    <p className="font-bold text-gray-900">{seg.name}</p>
                    <p className="text-gray-500">
                      {seg.code} · {seg.road_type} · {seg.length_km} km
                    </p>
                    <div className="pt-1 border-t border-gray-100 space-y-0.5">
                      <p>
                        Avg Congestion: <strong>{seg.avg_congestion_pct}%</strong> ({seg.congestion_category})
                      </p>
                      <p>
                        Avg Speed: <strong>{seg.avg_speed_kmph} km/h</strong>
                      </p>
                      <p>
                        Accident Risk: <strong>{seg.risk_score}/100</strong> ({seg.risk_category})
                      </p>
                      {seg.predicted_congestion_pct !== null && (
                        <p className="text-teal-700">
                          ML Predicted: <strong>{seg.predicted_congestion_pct}%</strong> ({seg.predicted_category})
                        </p>
                      )}
                    </div>
                  </div>
                </Popup>
              </Polyline>
            );
          })}

        {/* Accident Hotspots */}
        {layers.hotspots &&
          hotspots.map((h) => (
            <Circle
              key={h.id}
              center={[h.center_lat, h.center_lng]}
              radius={Math.max(220, h.radius_meters)}
              pathOptions={{
                color: riskColor(h.risk_category),
                fillColor: riskColor(h.risk_category),
                fillOpacity: 0.22,
                weight: 2,
              }}
            >
              <Popup>
                <div className="text-xs space-y-1 min-w-[190px]">
                  <p className="font-bold text-gray-900">{h.name}</p>
                  <p className="text-gray-500">Algorithm: {h.algorithm}</p>
                  <p>
                    Accidents: <strong>{h.accident_count}</strong> (Fatal: {h.fatal_count}, Severe: {h.severe_count})
                  </p>
                  <p>
                    Risk Score: <strong>{h.risk_score}</strong> ({h.risk_category})
                  </p>
                  <p className="text-gray-600">{h.dominant_accident_type}</p>
                </div>
              </Popup>
            </Circle>
          ))}

        {/* Active Incidents */}
        {layers.incidents &&
          incidents.map((inc) => (
            <CircleMarker
              key={inc.id}
              center={[inc.latitude, inc.longitude]}
              radius={7}
              pathOptions={{
                color: '#FFFFFF',
                fillColor: inc.priority === 'critical' ? '#DC2626' : '#EA580C',
                fillOpacity: 0.95,
                weight: 2,
              }}
            >
              <Popup>
                <div className="text-xs space-y-1">
                  <p className="font-bold text-gray-900">{inc.title}</p>
                  <p>
                    Priority: <strong className="uppercase">{inc.priority}</strong> · Status: {inc.status}
                  </p>
                  {inc.road_segment_name && <p className="text-gray-500">{inc.road_segment_name}</p>}
                </div>
              </Popup>
            </CircleMarker>
          ))}

        {/* Recommended Route Polylines */}
        {routes.map((rt, idx) => (
          <Polyline
            key={idx}
            positions={rt.coords}
            pathOptions={{
              color: rt.color,
              weight: idx === 0 ? 6 : 4,
              opacity: idx === 0 ? 0.95 : 0.78,
              dashArray: rt.dashed ? '8 6' : undefined,
            }}
          >
            <Popup>
              <div className="text-xs font-semibold">{rt.label}</div>
            </Popup>
          </Polyline>
        ))}
      </MapContainer>
    </div>
  );
};
