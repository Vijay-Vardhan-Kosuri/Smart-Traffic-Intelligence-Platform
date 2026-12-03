import React, { useEffect, useState, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Activity,
  Gauge,
  ShieldAlert,
  BellRing,
  Clock,
  MapPin,
  Database,
  Cpu,
  ArrowUpRight,
  AlertTriangle,
  Filter,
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
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import { apiClient, extractApiError } from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import {
  StatCard,
  StatusBadge,
  DataSourceBadge,
  LoadingState,
} from '../../components/common/UIPrimitives';
import { VijayawadaMap } from '../../components/maps/VijayawadaMap';
import type { City, RoadSegment } from '../../types';

const RISK_COLORS: Record<string, string> = {
  Low: '#059669',
  Moderate: '#D97706',
  High: '#EA580C',
  Critical: '#DC2626',
};

export const MainIntelligenceDashboard: React.FC = () => {
  const { user, hasRole } = useAuth();
  const { addToast } = useToast();
  const navigate = useNavigate();

  const [loading, setLoading] = useState(true);
  const [overview, setOverview] = useState<any>(null);
  const [mapData, setMapData] = useState<any>(null);
  const [cities, setCities] = useState<City[]>([]);
  const [segments, setSegments] = useState<RoadSegment[]>([]);

  const [cityId, setCityId] = useState<string>('');
  const [segmentId, setSegmentId] = useState<string>('');
  const [dateFrom, setDateFrom] = useState<string>('');
  const [dateTo, setDateTo] = useState<string>('');

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const params: Record<string, string> = {};
      if (cityId) params.city_id = cityId;
      if (segmentId) params.road_segment_id = segmentId;
      if (dateFrom) params.date_from = dateFrom;
      if (dateTo) params.date_to = dateTo;

      const [ovRes, mapRes, cityRes, segRes] = await Promise.all([
        apiClient.get('/dashboard/overview/', { params }),
        apiClient.get('/geo/map-layers/', { params }),
        apiClient.get('/geo/cities/'),
        apiClient.get('/geo/segments/', { params: cityId ? { city: cityId } : {} }),
      ]);
      setOverview(ovRes.data);
      setMapData(mapRes.data);
      setCities(cityRes.data || []);
      setSegments(segRes.data || []);
    } catch (err) {
      addToast(extractApiError(err, 'Failed to load dashboard intelligence'), 'error');
    } finally {
      setLoading(false);
    }
  }, [cityId, segmentId, dateFrom, dateTo, addToast]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  if (loading && !overview) {
    return <LoadingState label="Aggregating Vijayawada traffic & safety intelligence..." />;
  }

  const kpis = overview?.kpis || {};

  const roleSummary = () => {
    switch (user?.role_slug) {
      case 'super_admin':
        return {
          title: 'Super Admin Command Center',
          subtitle: 'Full platform governance, RBAC administration, ML model approval, and system audit telemetry.',
          actions: [
            { label: 'Manage Users & Roles', to: '/admin/users' },
            { label: 'Review ML Models', to: '/ml-models' },
            { label: 'Audit & Health', to: '/admin/audit' },
          ],
        };
      case 'traffic_control_admin':
        return {
          title: 'Traffic Control Authority Dashboard',
          subtitle: 'City-wide congestion monitoring, peak-hour forecasting, incident dispatch, and traffic report generation.',
          actions: [
            { label: 'Peak Forecasting', to: '/forecasting' },
            { label: 'Dispatch Incidents', to: '/alerts' },
            { label: 'Generate Reports', to: '/reports' },
          ],
        };
      case 'traffic_operations_officer':
        return {
          title: `Field Operations Dashboard · ${user.assigned_zone || 'Vijayawada'}`,
          subtitle: 'Monitor assigned corridor alerts, acknowledge incidents, add operational notes, and track resolution.',
          actions: [
            { label: 'Manage Active Incidents', to: '/alerts' },
            { label: 'Alternative Routes', to: '/routes' },
            { label: 'Live Map View', to: '/map' },
          ],
        };
      case 'road_safety_analyst':
        return {
          title: 'Road Safety & Accident Intelligence Dashboard',
          subtitle: 'Inspect historical crash patterns, DBSCAN/K-Means hotspots, corridor risk scores, and safety reports.',
          actions: [
            { label: 'Hotspot Clustering', to: '/hotspots' },
            { label: 'Risk Classification', to: '/accident-risk' },
            { label: 'Safety Reports', to: '/reports' },
          ],
        };
      case 'data_scientist':
        return {
          title: 'Data Science & ML Engineering Workspace',
          subtitle: 'Upload and clean datasets, train congestion & risk models, evaluate chronological splits, and submit for approval.',
          actions: [
            { label: 'Dataset Studio', to: '/datasets' },
            { label: 'ML Model Lab', to: '/ml-models' },
            { label: 'Congestion Simulator', to: '/congestion-predict' },
          ],
        };
      default:
        return {
          title: 'Citizen Mobility & Road Advisory Portal',
          subtitle: 'Search Vijayawada road conditions, inspect predicted peak hours, discover safer routes, and report road hazards.',
          actions: [
            { label: 'Search Any Corridor', to: '/search' },
            { label: 'Route Advisor', to: '/routes' },
            { label: 'Report Road Incident', to: '/alerts' },
          ],
        };
    }
  };

  const roleBanner = roleSummary();

  return (
    <div className="space-y-6">
      {/* Role Header & Quick Actions */}
      <div className="saas-card p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 flex-wrap">
            <h1 className="text-xl font-bold text-gray-900">{roleBanner.title}</h1>
            <DataSourceBadge sourceType="SYNTHETIC_DEMO" />
          </div>
          <p className="text-xs text-gray-600 mt-1">{roleBanner.subtitle}</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {roleBanner.actions.map((act) => (
            <button
              key={act.to}
              onClick={() => navigate(act.to)}
              className="btn-secondary text-xs"
            >
              {act.label} <ArrowUpRight className="w-3.5 h-3.5 text-teal-700" />
            </button>
          ))}
        </div>
      </div>

      {/* Filters */}
      <div className="saas-card p-4 flex flex-wrap items-end gap-3">
        <div className="flex items-center gap-1.5 text-xs font-semibold text-gray-700 mr-2 self-center">
          <Filter className="w-3.5 h-3.5 text-teal-700" /> Filters:
        </div>
        <div className="w-44">
          <label className="block text-[11px] font-medium text-gray-500 mb-1">City</label>
          <select
            className="saas-input py-1.5 text-xs"
            value={cityId}
            onChange={(e) => setCityId(e.target.value)}
          >
            <option value="">Vijayawada (Primary)</option>
            {cities.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}, {c.state}
              </option>
            ))}
          </select>
        </div>
        <div className="w-60">
          <label className="block text-[11px] font-medium text-gray-500 mb-1">Road Segment</label>
          <select
            className="saas-input py-1.5 text-xs"
            value={segmentId}
            onChange={(e) => setSegmentId(e.target.value)}
          >
            <option value="">All Monitored Corridors</option>
            {segments.map((s) => (
              <option key={s.id} value={s.id}>
                {s.code} · {s.name}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-[11px] font-medium text-gray-500 mb-1">From Date</label>
          <input
            type="date"
            className="saas-input py-1.5 text-xs"
            value={dateFrom}
            onChange={(e) => setDateFrom(e.target.value)}
          />
        </div>
        <div>
          <label className="block text-[11px] font-medium text-gray-500 mb-1">To Date</label>
          <input
            type="date"
            className="saas-input py-1.5 text-xs"
            value={dateTo}
            onChange={(e) => setDateTo(e.target.value)}
          />
        </div>
        {(cityId || segmentId || dateFrom || dateTo) && (
          <button
            onClick={() => {
              setCityId('');
              setSegmentId('');
              setDateFrom('');
              setDateTo('');
            }}
            className="btn-secondary text-xs py-1.5"
          >
            Reset
          </button>
        )}
      </div>

      {/* Primary KPI Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="Monitored Road Segments"
          value={kpis.total_monitored_segments ?? 0}
          subtitle={`${kpis.total_traffic_observations ?? 0} traffic observations`}
          icon={<Activity className="w-5 h-5" />}
          accent="teal"
        />
        <StatCard
          title="Average Congestion"
          value={`${kpis.avg_congestion_pct ?? 0}%`}
          subtitle={`${kpis.high_congestion_segments ?? 0} high-congestion corridors · ${kpis.avg_speed_kmph ?? 0} km/h avg`}
          icon={<Gauge className="w-5 h-5" />}
          accent="amber"
        />
        <StatCard
          title="Recorded Accidents"
          value={kpis.total_recorded_accidents ?? 0}
          subtitle={`${kpis.high_risk_accident_zones ?? 0} high/critical hotspot clusters`}
          icon={<ShieldAlert className="w-5 h-5" />}
          accent="red"
        />
        <StatCard
          title="Peak Hours & Active Alerts"
          value={`${overview?.peak_hours?.[0]?.hour || '18:00'} Peak`}
          subtitle={`${kpis.active_traffic_alerts ?? 0} alerts · ${kpis.open_incidents ?? 0} open incidents`}
          icon={<BellRing className="w-5 h-5" />}
          accent="amber"
        />
      </div>

      {/* Charts Row 1 */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="saas-card p-5">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-sm font-bold text-gray-900">Traffic Congestion Trend (Daily)</h2>
              <p className="text-xs text-gray-500">Average corridor congestion % over recent days</p>
            </div>
            <Clock className="w-4 h-4 text-teal-700" />
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={overview?.congestion_trend || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} unit="%" />
                <Tooltip />
                <Area
                  type="monotone"
                  dataKey="avg_congestion"
                  name="Avg Congestion %"
                  stroke="#0F766E"
                  fill="#CCFBF1"
                  strokeWidth={2}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="saas-card p-5">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-sm font-bold text-gray-900">Hourly Traffic Distribution</h2>
              <p className="text-xs text-gray-500">Diurnal vehicle volume & morning/evening peaks</p>
            </div>
            <Activity className="w-4 h-4 text-amber-600" />
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={overview?.hourly_distribution || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                <XAxis dataKey="hour" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="avg_volume" name="Avg Vehicle Count" fill="#0D9488" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Charts Row 2 */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <div className="saas-card p-5 lg:col-span-2">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-sm font-bold text-gray-900">Accident Frequency by Corridor</h2>
              <p className="text-xs text-gray-500">Top corridors ranked by historical accident count</p>
            </div>
            <ShieldAlert className="w-4 h-4 text-red-600" />
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={overview?.accident_by_segment || []} layout="vertical" margin={{ left: 24 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                <XAxis type="number" tick={{ fontSize: 11 }} />
                <YAxis
                  type="category"
                  dataKey="road_segment__code"
                  tick={{ fontSize: 11 }}
                  width={90}
                />
                <Tooltip />
                <Bar dataKey="count" name="Total Accidents" fill="#EA580C" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="saas-card p-5">
          <h2 className="text-sm font-bold text-gray-900">Road-Risk Distribution</h2>
          <p className="text-xs text-gray-500 mb-3">Segments categorized by composite safety risk</p>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={overview?.road_risk_distribution || []}
                  dataKey="count"
                  nameKey="category"
                  innerRadius={45}
                  outerRadius={75}
                  paddingAngle={3}
                >
                  {(overview?.road_risk_distribution || []).map((entry: any) => (
                    <Cell key={entry.category} fill={RISK_COLORS[entry.category] || '#6B7280'} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="flex flex-wrap justify-center gap-3 text-xs">
            {(overview?.road_risk_distribution || []).map((item: any) => (
              <div key={item.category} className="flex items-center gap-1.5">
                <span
                  className="w-2.5 h-2.5 rounded-full"
                  style={{ backgroundColor: RISK_COLORS[item.category] }}
                />
                <span className="text-gray-700">
                  {item.category}: <strong>{item.count}</strong>
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Geospatial Heatmap + Active Alerts */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <div className="saas-card p-5 lg:col-span-2">
          <div className="flex items-center justify-between mb-3">
            <div>
              <h2 className="text-sm font-bold text-gray-900 flex items-center gap-2">
                <MapPin className="w-4 h-4 text-teal-700" />
                City-Level Geospatial Congestion & Hotspot Map
              </h2>
              <p className="text-xs text-gray-500">
                Click any road segment or DBSCAN hotspot circle for metrics
              </p>
            </div>
            <button onClick={() => navigate('/map')} className="btn-secondary text-xs">
              Full Map Explorer
            </button>
          </div>
          <VijayawadaMap
            center={
              overview?.city
                ? [overview.city.center_lat, overview.city.center_lng]
                : [16.5062, 80.648]
            }
            height="360px"
            segments={mapData?.segments || []}
            hotspots={mapData?.hotspots || []}
            incidents={mapData?.incidents || []}
          />
        </div>

        <div className="saas-card p-5 flex flex-col">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-bold text-gray-900 flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-amber-600" />
              Active Traffic & Safety Alerts
            </h2>
            <button onClick={() => navigate('/alerts')} className="text-xs text-teal-700 font-semibold">
              View all
            </button>
          </div>
          <div className="space-y-2.5 flex-1 overflow-y-auto">
            {(overview?.active_alerts || []).map((al: any) => (
              <div key={al.id} className="p-3 rounded-lg border border-gray-200 bg-[#F7F7F5] space-y-1">
                <div className="flex items-center justify-between gap-2">
                  <StatusBadge label={al.severity} />
                  <span className="text-[11px] text-gray-500">{al.road_segment_name}</span>
                </div>
                <p className="text-xs font-semibold text-gray-900">{al.title}</p>
                <p className="text-[11px] text-gray-600 leading-snug">{al.message}</p>
              </div>
            ))}
          </div>

          {hasRole('super_admin', 'data_scientist') && (
            <div className="mt-4 pt-3 border-t border-gray-200">
              <p className="text-[11px] font-semibold text-gray-500 uppercase mb-2 flex items-center gap-1">
                <Cpu className="w-3.5 h-3.5 text-teal-700" /> Active Deployed Models
              </p>
              <div className="space-y-1.5">
                {(overview?.active_models || []).map((m: any) => (
                  <div key={m.id} className="text-xs flex items-center justify-between bg-teal-50/60 px-2.5 py-1.5 rounded">
                    <span className="font-medium text-gray-800 truncate">{m.name}</span>
                    <span className="font-mono text-[11px] text-teal-800">{m.version_tag}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Recent Incidents Table */}
      <div className="saas-card p-5">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="text-sm font-bold text-gray-900">Recent Road Incidents & Operations Log</h2>
            <p className="text-xs text-gray-500">Live status of reported bottlenecks, signal issues, and safety incidents</p>
          </div>
          <button onClick={() => navigate('/alerts')} className="btn-secondary text-xs">
            Manage Incidents
          </button>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="border-b border-gray-200 text-gray-500 uppercase">
                <th className="py-2.5 pr-4">Incident</th>
                <th className="py-2.5 pr-4">Location / Corridor</th>
                <th className="py-2.5 pr-4">Priority</th>
                <th className="py-2.5 pr-4">Status</th>
                <th className="py-2.5 pr-4">Assigned Officer</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {(overview?.recent_incidents || []).map((inc: any) => (
                <tr key={inc.id} className="hover:bg-gray-50">
                  <td className="py-2.5 pr-4 font-semibold text-gray-900">{inc.title}</td>
                  <td className="py-2.5 pr-4 text-gray-600">
                    {inc.location_name || inc.road_segment_name || 'Vijayawada'}
                  </td>
                  <td className="py-2.5 pr-4">
                    <StatusBadge label={inc.priority} />
                  </td>
                  <td className="py-2.5 pr-4">
                    <StatusBadge label={inc.status} />
                  </td>
                  <td className="py-2.5 pr-4 text-gray-600">{inc.assigned_to_name}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
