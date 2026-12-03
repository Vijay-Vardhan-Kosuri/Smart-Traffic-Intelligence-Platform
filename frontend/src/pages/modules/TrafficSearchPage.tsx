import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  Search,
  History,
  MapPin,
  Gauge,
  ShieldAlert,
  Clock,
  Route as RouteIcon,
} from 'lucide-react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from 'recharts';
import { apiClient, extractApiError } from '../../api/client';
import { useToast } from '../../context/ToastContext';
import {
  DataSourceBadge,
  StatusBadge,
  LoadingState,
} from '../../components/common/UIPrimitives';
import { VijayawadaMap } from '../../components/maps/VijayawadaMap';

const QUICK_CORRIDORS = [
  'Benz Circle',
  'MG Road',
  'Eluru Road',
  'Bandar Road',
  'Kanuru',
  'Ramavarappadu Ring',
  'Auto Nagar',
  'Bhavanipuram',
  'Vijayawada Railway Station',
];

export const TrafficSearchPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const { addToast } = useToast();

  const [query, setQuery] = useState(searchParams.get('q') || 'Benz Circle');
  const [suggestions, setSuggestions] = useState<any[]>([]);
  const [showSuggest, setShowSuggest] = useState(false);
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [history, setHistory] = useState<string[]>(() => {
    const saved = localStorage.getItem('stai_search_history');
    return saved ? JSON.parse(saved) : ['Benz Circle', 'MG Road', 'Eluru Road'];
  });

  const executeSearch = async (qStr: string) => {
    const clean = qStr.trim();
    if (!clean) return;
    setQuery(clean);
    setShowSuggest(false);
    setLoading(true);
    try {
      const params: Record<string, string> = { q: clean };
      if (dateFrom) params.date_from = dateFrom;
      if (dateTo) params.date_to = dateTo;
      const res = await apiClient.get('/traffic/search/', { params });
      setResult(res.data);
      const updated = [clean, ...history.filter((h) => h.toLowerCase() !== clean.toLowerCase())].slice(0, 6);
      setHistory(updated);
      localStorage.setItem('stai_search_history', JSON.stringify(updated));
    } catch (err) {
      addToast(extractApiError(err, 'Search failed'), 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    executeSearch(searchParams.get('q') || 'Benz Circle');
  }, []);

  useEffect(() => {
    const t = setTimeout(async () => {
      if (!query.trim()) return;
      try {
        const res = await apiClient.get('/traffic/autocomplete/', { params: { q: query } });
        setSuggestions(res.data.suggestions || []);
      } catch {
        setSuggestions([]);
      }
    }, 220);
    return () => clearTimeout(t);
  }, [query]);

  return (
    <div className="space-y-6">
      {/* Ahrefs-Style Search Card */}
      <div className="saas-card p-6">
        <div className="max-w-4xl">
          <h1 className="text-xl font-bold text-gray-900">Traffic Intelligence Search</h1>
          <p className="text-xs text-gray-500 mt-1">
            Inspect any Vijayawada city zone, locality, road corridor, junction, segment code, or
            latitude,longitude pair.
          </p>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              executeSearch(query);
            }}
            className="mt-4 relative"
          >
            <div className="flex flex-col md:flex-row gap-2">
              <div className="relative flex-1">
                <Search className="w-4 h-4 text-gray-400 absolute left-3.5 top-3" />
                <input
                  className="saas-input pl-10 py-2.5"
                  value={query}
                  onFocus={() => setShowSuggest(true)}
                  onChange={(e) => {
                    setQuery(e.target.value);
                    setShowSuggest(true);
                  }}
                  placeholder="Search e.g. Benz Circle, MG Road, VJA-SEG-01, or 16.4971,80.6562"
                />
                {showSuggest && suggestions.length > 0 && (
                  <div className="absolute left-0 right-0 top-11 bg-white border border-gray-200 rounded-xl shadow-lg z-30 max-h-60 overflow-y-auto">
                    {suggestions.map((s, idx) => (
                      <button
                        key={idx}
                        type="button"
                        onClick={() => executeSearch(s.label)}
                        className="w-full text-left px-3.5 py-2 hover:bg-teal-50 flex items-center justify-between border-b border-gray-100 last:border-b-0"
                      >
                        <div>
                          <p className="text-xs font-semibold text-gray-900">{s.label}</p>
                          <p className="text-[11px] text-gray-500">{s.sublabel}</p>
                        </div>
                        <span className="text-[10px] uppercase font-semibold px-1.5 py-0.5 rounded bg-gray-100 text-gray-600">
                          {s.type}
                        </span>
                      </button>
                    ))}
                  </div>
                )}
              </div>
              <input
                type="date"
                className="saas-input md:w-40"
                value={dateFrom}
                onChange={(e) => setDateFrom(e.target.value)}
                title="From Date"
              />
              <input
                type="date"
                className="saas-input md:w-40"
                value={dateTo}
                onChange={(e) => setDateTo(e.target.value)}
                title="To Date"
              />
              <button type="submit" disabled={loading} className="btn-primary px-5">
                {loading ? 'Searching...' : 'Analyze'}
              </button>
            </div>
          </form>

          {/* Quick Corridors & History */}
          <div className="mt-4 flex flex-wrap items-center gap-2">
            {QUICK_CORRIDORS.map((loc) => (
              <button
                key={loc}
                type="button"
                onClick={() => executeSearch(loc)}
                className={`px-2.5 py-1 rounded-md text-xs font-medium border ${
                  query.toLowerCase() === loc.toLowerCase()
                    ? 'bg-teal-700 text-white border-teal-700'
                    : 'bg-gray-50 text-gray-700 border-gray-200 hover:border-teal-500'
                }`}
              >
                {loc}
              </button>
            ))}
          </div>

          {history.length > 0 && (
            <div className="mt-3 flex flex-wrap items-center gap-2 text-xs text-gray-500">
              <History className="w-3.5 h-3.5" />
              <span>Recent:</span>
              {history.map((h) => (
                <button
                  key={h}
                  type="button"
                  onClick={() => executeSearch(h)}
                  className="text-teal-700 hover:underline"
                >
                  {h}
                </button>
              ))}
            </div>
          )}
        </div>
      </div>

      {loading && <LoadingState label="Running corridor traffic & safety intelligence..." />}

      {result?.found && !loading && (
        <>
          {/* Corridor Header Summary */}
          <div className="saas-card p-5">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 pb-4 border-b border-gray-200">
              <div>
                <div className="flex items-center gap-2 flex-wrap">
                  <h2 className="text-lg font-bold text-gray-900">{result.road_segment?.name}</h2>
                  <span className="font-mono text-xs px-2 py-0.5 rounded bg-gray-100 text-gray-700">
                    {result.road_segment?.code}
                  </span>
                  <DataSourceBadge sourceType={result.current_traffic?.data_source_type} />
                </div>
                <p className="text-xs text-gray-500 mt-1">
                  {result.matched_location?.name} ({result.matched_location?.zone_name}) ·{' '}
                  {result.road_segment?.road_type} · {result.road_segment?.lanes} lanes ·{' '}
                  {result.road_segment?.length_km} km · Capacity{' '}
                  {result.road_segment?.capacity_veh_per_hr} veh/hr · Speed limit{' '}
                  {result.road_segment?.speed_limit_kmph} km/h
                </p>
              </div>
              <div className="text-xs text-gray-500">
                Observations analyzed: <strong>{result.historical_summary?.observation_count}</strong>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mt-4">
              <div className="p-4 rounded-xl bg-[#F7F7F5] border border-gray-200">
                <p className="text-xs text-gray-500 font-medium">Latest Observed Congestion</p>
                <div className="flex items-center justify-between mt-1">
                  <span className="text-2xl font-bold text-gray-900">
                    {result.current_traffic?.congestion_pct ?? '--'}%
                  </span>
                  <StatusBadge label={result.current_traffic?.congestion_level || 'Unavailable'} />
                </div>
                <p className="text-[11px] text-gray-500 mt-1">
                  Speed: {result.current_traffic?.avg_speed_kmph} km/h · Vol:{' '}
                  {result.current_traffic?.vehicle_count} veh/hr
                </p>
              </div>

              <div className="p-4 rounded-xl bg-[#F7F7F5] border border-gray-200">
                <div className="flex items-center justify-between">
                  <p className="text-xs text-gray-500 font-medium">Predicted Congestion</p>
                  <DataSourceBadge isPrediction />
                </div>
                <div className="flex items-center justify-between mt-1">
                  <span className="text-2xl font-bold text-teal-800">
                    {result.congestion_prediction?.model_available
                      ? `${result.congestion_prediction.congestion_pct}%`
                      : 'N/A'}
                  </span>
                  {result.congestion_prediction?.model_available && (
                    <StatusBadge label={result.congestion_prediction.congestion_category} />
                  )}
                </div>
                <p className="text-[11px] text-gray-500 mt-1">
                  {result.congestion_prediction?.model_available
                    ? `Expected speed ${result.congestion_prediction.expected_speed_kmph} km/h`
                    : result.congestion_prediction?.message}
                </p>
              </div>

              <div className="p-4 rounded-xl bg-[#F7F7F5] border border-gray-200">
                <p className="text-xs text-gray-500 font-medium">Accident Risk Score</p>
                <div className="flex items-center justify-between mt-1">
                  <span className="text-2xl font-bold text-gray-900">
                    {result.accident_risk_prediction?.model_available
                      ? `${result.accident_risk_prediction.risk_score}/100`
                      : 'N/A'}
                  </span>
                  {result.accident_risk_prediction?.model_available && (
                    <StatusBadge label={result.accident_risk_prediction.risk_category} />
                  )}
                </div>
                <p className="text-[11px] text-gray-500 mt-1">
                  Historical records on corridor: {result.accident_history?.total_accidents ?? 0}
                </p>
              </div>

              <div className="p-4 rounded-xl bg-[#F7F7F5] border border-gray-200">
                <p className="text-xs text-gray-500 font-medium">Peak Traffic Windows</p>
                <div className="flex items-center gap-1.5 mt-1">
                  <Clock className="w-4 h-4 text-amber-600" />
                  <span className="text-lg font-bold text-gray-900">
                    {(result.peak_hours || []).map((p: any) => p.hour).join(', ')}
                  </span>
                </div>
                <p className="text-[11px] text-gray-500 mt-1">
                  Max observed congestion: {result.historical_summary?.max_congestion_pct}%
                </p>
              </div>
            </div>
          </div>

          {/* Charts + Map */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <div className="saas-card p-5">
              <h3 className="text-sm font-bold text-gray-900 flex items-center gap-2 mb-3">
                <Gauge className="w-4 h-4 text-teal-700" /> Historical Congestion Trend
              </h3>
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={result.daily_trend || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                    <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} unit="%" />
                    <Tooltip />
                    <Area
                      type="monotone"
                      dataKey="avg_congestion"
                      name="Congestion %"
                      stroke="#0F766E"
                      fill="#CCFBF1"
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="saas-card p-5">
              <h3 className="text-sm font-bold text-gray-900 flex items-center gap-2 mb-3">
                <Clock className="w-4 h-4 text-amber-600" /> Hourly Demand Profile
              </h3>
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={result.hourly_profile || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                    <XAxis dataKey="hour" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="avg_volume" name="Vehicles/hr" fill="#0D9488" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Map + Nearby Hotspots & Alternative Route */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
            <div className="saas-card p-5 lg:col-span-2">
              <h3 className="text-sm font-bold text-gray-900 flex items-center gap-2 mb-3">
                <MapPin className="w-4 h-4 text-teal-700" /> Corridor Geospatial Context
              </h3>
              <VijayawadaMap
                center={
                  result.matched_location
                    ? [result.matched_location.latitude, result.matched_location.longitude]
                    : [16.5062, 80.648]
                }
                zoom={14}
                height="320px"
                segments={[
                  {
                    ...result.road_segment,
                    avg_congestion_pct: result.historical_summary?.avg_congestion_pct || 45,
                    congestion_category: result.current_traffic?.congestion_level || 'Moderate',
                    avg_speed_kmph: result.historical_summary?.avg_speed_kmph || 30,
                    avg_volume: result.historical_summary?.avg_vehicle_volume || 1200,
                    accident_count: result.accident_history?.total_accidents || 0,
                    risk_score: result.accident_risk_prediction?.risk_score || 40,
                    risk_category: result.accident_risk_prediction?.risk_category || 'Moderate',
                    predicted_congestion_pct: result.congestion_prediction?.congestion_pct ?? null,
                    predicted_category: result.congestion_prediction?.congestion_category ?? null,
                  },
                ]}
                hotspots={result.nearby_hotspots || []}
                routes={
                  result.route_preview?.primary_route
                    ? [
                        {
                          label: 'Suggested Route',
                          color: '#0F766E',
                          coords: result.route_preview.primary_route.polyline_coords || [],
                        },
                      ]
                    : []
                }
              />
            </div>

            <div className="saas-card p-5 space-y-4">
              <div>
                <h3 className="text-sm font-bold text-gray-900 flex items-center gap-2 mb-2">
                  <ShieldAlert className="w-4 h-4 text-red-600" /> Nearby High-Risk Locations
                </h3>
                <div className="space-y-2">
                  {(result.nearby_hotspots || []).map((h: any) => (
                    <div key={h.id} className="p-2.5 rounded-lg bg-[#F7F7F5] border border-gray-200 text-xs">
                      <div className="flex items-center justify-between">
                        <span className="font-semibold text-gray-900">{h.name}</span>
                        <StatusBadge label={h.risk_category} />
                      </div>
                      <p className="text-[11px] text-gray-500 mt-1">
                        {h.distance_km} km away · {h.accident_count} accidents · Risk {h.risk_score}
                      </p>
                    </div>
                  ))}
                </div>
              </div>

              {result.route_preview?.primary_route && (
                <div className="pt-3 border-t border-gray-200">
                  <h3 className="text-sm font-bold text-gray-900 flex items-center gap-2 mb-2">
                    <RouteIcon className="w-4 h-4 text-teal-700" /> Suggested Route Preview
                  </h3>
                  <div className="p-3 rounded-lg bg-teal-50/60 border border-teal-200 text-xs space-y-1">
                    <p className="font-semibold text-teal-900">
                      {result.route_preview.origin?.name} → {result.route_preview.destination?.name}
                    </p>
                    <p>
                      Distance: <strong>{result.route_preview.primary_route.distance_km} km</strong> · Est. Time:{' '}
                      <strong>{result.route_preview.primary_route.estimated_travel_time_min} min</strong>
                    </p>
                    <p className="text-[11px] text-gray-600">{result.route_preview.disclaimer}</p>
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Accident History Table */}
          <div className="saas-card p-5">
            <h3 className="text-sm font-bold text-gray-900 mb-3">
              Corridor Accident History ({result.accident_history?.total_accidents || 0} records)
            </h3>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs border-collapse">
                <thead>
                  <tr className="border-b border-gray-200 text-gray-500 uppercase">
                    <th className="py-2 pr-4">Date & Time</th>
                    <th className="py-2 pr-4">Severity</th>
                    <th className="py-2 pr-4">Type</th>
                    <th className="py-2 pr-4">Weather / Road</th>
                    <th className="py-2 pr-4">Contributing Factor</th>
                    <th className="py-2 pr-4">Source</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {(result.accident_history?.recent_records || []).map((rec: any) => (
                    <tr key={rec.id}>
                      <td className="py-2 pr-4 font-mono">{new Date(rec.occurred_at).toLocaleString()}</td>
                      <td className="py-2 pr-4"><StatusBadge label={rec.severity} /></td>
                      <td className="py-2 pr-4 text-gray-900">{rec.accident_type}</td>
                      <td className="py-2 pr-4 text-gray-600">{rec.weather_condition} / {rec.road_condition}</td>
                      <td className="py-2 pr-4 text-gray-600">{rec.contributing_factor}</td>
                      <td className="py-2 pr-4"><DataSourceBadge sourceType={rec.data_source_type} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
};
