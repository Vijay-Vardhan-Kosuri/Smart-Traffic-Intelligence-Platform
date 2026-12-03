import React, { useEffect, useState } from 'react';
import { Route as RouteIcon, Navigation, ShieldCheck, AlertTriangle } from 'lucide-react';
import { apiClient, extractApiError } from '../../api/client';
import { useToast } from '../../context/ToastContext';
import { StatusBadge } from '../../components/common/UIPrimitives';
import { VijayawadaMap } from '../../components/maps/VijayawadaMap';
import type { LocationNode } from '../../types';

export const RouteRecommendationPage: React.FC = () => {
  const { addToast } = useToast();
  const [locations, setLocations] = useState<LocationNode[]>([]);
  const [originId, setOriginId] = useState('');
  const [destId, setDestId] = useState('');
  const [criteria, setCriteria] = useState('balanced');
  const [loading, setLoading] = useState(false);
  const [routeData, setRouteData] = useState<any>(null);

  useEffect(() => {
    apiClient.get('/geo/locations/').then((res) => {
      const list: LocationNode[] = res.data || [];
      setLocations(list);
      const benz = list.find((l) => l.name === 'Benz Circle') || list[0];
      const railway = list.find((l) => l.name === 'Vijayawada Railway Station') || list[1];
      if (benz) setOriginId(String(benz.id));
      if (railway) setDestId(String(railway.id));
    });
  }, []);

  const findRoutes = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!originId || !destId) return;
    setLoading(true);
    try {
      const res = await apiClient.post('/routing/recommend/', {
        origin_id: Number(originId),
        destination_id: Number(destId),
        criteria,
      });
      setRouteData(res.data);
      addToast('Primary & alternative routes computed on OpenStreetMap graph.', 'success');
    } catch (err) {
      addToast(extractApiError(err, 'Route recommendation failed'), 'error');
    } finally {
      setLoading(false);
    }
  };

  const mapRoutes = routeData
    ? [
        {
          label: routeData.primary_route.route_label,
          color: '#0F766E',
          coords: routeData.primary_route.polyline_coords || [],
        },
        ...(routeData.alternative_routes || []).map((alt: any, idx: number) => ({
          label: alt.route_label,
          color: idx === 0 ? '#D97706' : '#4B5563',
          dashed: true,
          coords: alt.polyline_coords || [],
        })),
      ]
    : [];

  const allRoutes = routeData
    ? [routeData.primary_route, ...(routeData.alternative_routes || [])]
    : [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-gray-900">Alternative Route Recommendation Engine</h1>
        <p className="text-xs text-gray-500 mt-0.5">
          Graph-based OpenStreetMap corridor routing factoring predicted congestion, accident risk exposure, and active incidents.
        </p>
      </div>

      <form onSubmit={findRoutes} className="saas-card p-5 grid grid-cols-1 md:grid-cols-4 gap-4 items-end">
        <div>
          <label className="block text-xs font-semibold text-gray-700 mb-1">Starting Location</label>
          <select className="saas-input" value={originId} onChange={(e) => setOriginId(e.target.value)}>
            {locations.map((loc) => (
              <option key={loc.id} value={loc.id}>
                {loc.name} ({loc.locality_type})
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs font-semibold text-gray-700 mb-1">Destination</label>
          <select className="saas-input" value={destId} onChange={(e) => setDestId(e.target.value)}>
            {locations.map((loc) => (
              <option key={loc.id} value={loc.id}>
                {loc.name} ({loc.locality_type})
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs font-semibold text-gray-700 mb-1">Optimization Criteria</label>
          <select className="saas-input" value={criteria} onChange={(e) => setCriteria(e.target.value)}>
            <option value="balanced">Balanced (Time + Congestion + Safety)</option>
            <option value="fastest">Minimum Estimated Travel Time</option>
            <option value="lowest_congestion">Lowest Predicted Congestion</option>
            <option value="safest">Lowest Accident-Risk Exposure</option>
          </select>
        </div>

        <button type="submit" disabled={loading} className="btn-primary py-2.5">
          <Navigation className="w-4 h-4" />
          {loading ? 'Routing...' : 'Recommend Routes'}
        </button>
      </form>

      {routeData && (
        <>
          <div className="p-3.5 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900 flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0" />
            <span>{routeData.disclaimer}</span>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
            <div className="saas-card p-5 lg:col-span-2">
              <h2 className="text-sm font-bold text-gray-900 flex items-center gap-2 mb-3">
                <RouteIcon className="w-4 h-4 text-teal-700" />
                OpenStreetMap Route Geometry (Teal = Primary · Amber/Grey Dashed = Alternatives)
              </h2>
              <VijayawadaMap
                center={[routeData.origin.lat, routeData.origin.lng]}
                zoom={13}
                height="420px"
                routes={mapRoutes}
                layers={{
                  congestion: false,
                  hotspots: true,
                  highRisk: false,
                  incidents: true,
                  predicted: false,
                }}
              />
            </div>

            <div className="space-y-4">
              {allRoutes.map((rt: any, idx: number) => (
                <div
                  key={idx}
                  className={`saas-card p-4 space-y-2.5 ${
                    idx === 0 ? 'border-teal-600 ring-1 ring-teal-600/20' : ''
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm font-bold text-gray-900">{rt.route_label}</span>
                    <StatusBadge label={rt.congestion_level} />
                  </div>
                  <div className="grid grid-cols-3 gap-2 text-xs bg-[#F7F7F5] p-2.5 rounded-lg">
                    <div>
                      <p className="text-gray-500">Distance</p>
                      <p className="font-bold text-gray-900">{rt.distance_km} km</p>
                    </div>
                    <div>
                      <p className="text-gray-500">Est. Time</p>
                      <p className="font-bold text-teal-800">{rt.estimated_travel_time_min} min</p>
                    </div>
                    <div>
                      <p className="text-gray-500">Risk Exp.</p>
                      <p className="font-bold text-gray-900">{rt.accident_risk_exposure}</p>
                    </div>
                  </div>
                  <p className="text-xs text-gray-600 flex items-start gap-1.5">
                    <ShieldCheck className="w-4 h-4 text-teal-700 shrink-0 mt-0.5" />
                    <span>{rt.reason}</span>
                  </p>
                  {rt.incident_warnings?.length > 0 && (
                    <p className="text-[11px] text-amber-800 bg-amber-50 px-2.5 py-1 rounded">
                      Active incidents along route: {rt.incident_warnings.join(', ')}
                    </p>
                  )}
                  <div className="text-[11px] text-gray-500 pt-1 border-t border-gray-100">
                    Corridors:{' '}
                    {(rt.segments_used || []).map((s: any) => s.from_node).join(' → ')} →{' '}
                    {rt.segments_used?.[rt.segments_used.length - 1]?.to_node || routeData.destination.name}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  );
};
