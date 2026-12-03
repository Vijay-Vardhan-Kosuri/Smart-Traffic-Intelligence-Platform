import React, { useEffect, useState, useCallback } from 'react';
import { MapPin, RefreshCw, ShieldAlert } from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from 'recharts';
import { apiClient, extractApiError } from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import { StatusBadge, LoadingState } from '../../components/common/UIPrimitives';
import { VijayawadaMap } from '../../components/maps/VijayawadaMap';
import type { AccidentHotspot } from '../../types';

export const AccidentHotspotsPage: React.FC = () => {
  const { hasPermission } = useAuth();
  const { addToast } = useToast();

  const [hotspots, setHotspots] = useState<AccidentHotspot[]>([]);
  const [analytics, setAnalytics] = useState<any>(null);
  const [algorithm, setAlgorithm] = useState<'DBSCAN' | 'KMEANS'>('DBSCAN');
  const [riskFilter, setRiskFilter] = useState('');
  const [severityFilter, setSeverityFilter] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [loading, setLoading] = useState(true);
  const [runningCluster, setRunningCluster] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const hParams: Record<string, string> = { algorithm };
      if (riskFilter) hParams.risk_category = riskFilter;
      const aParams: Record<string, string> = {};
      if (severityFilter) aParams.severity = severityFilter;
      if (dateFrom) aParams.date_from = dateFrom;
      if (dateTo) aParams.date_to = dateTo;

      const [hRes, aRes] = await Promise.all([
        apiClient.get('/accidents/hotspots/', { params: hParams }),
        apiClient.get('/accidents/analytics/', { params: aParams }),
      ]);
      setHotspots(hRes.data || []);
      setAnalytics(aRes.data);
    } catch (err) {
      addToast(extractApiError(err), 'error');
    } finally {
      setLoading(false);
    }
  }, [algorithm, riskFilter, severityFilter, dateFrom, dateTo, addToast]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const runClustering = async () => {
    setRunningCluster(true);
    try {
      const res = await apiClient.post('/accidents/hotspots/run_clustering/', {
        algorithm,
        eps_km: 0.55,
        min_samples: 3,
        n_clusters: 6,
        severity: severityFilter,
      });
      setHotspots(res.data.hotspots || []);
      addToast(
        `${algorithm} geospatial clustering detected ${res.data.cluster_count} hotspot zones.`,
        'success'
      );
    } catch (err) {
      addToast(extractApiError(err, 'Clustering failed'), 'error');
    } finally {
      setRunningCluster(false);
    }
  };

  if (loading && !analytics) {
    return <LoadingState label="Computing geospatial accident hotspots..." />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-gray-900">
            Geospatial Accident Hotspot Detection
          </h1>
          <p className="text-xs text-gray-500 mt-0.5">
            Spatial density clustering using DBSCAN & K-Means over GeoPandas / Shapely geometry.
          </p>
        </div>
        {hasPermission('accidents.analyze') && (
          <button onClick={runClustering} disabled={runningCluster} className="btn-primary text-xs">
            <RefreshCw className={`w-3.5 h-3.5 ${runningCluster ? 'animate-spin' : ''}`} />
            {runningCluster ? 'Clustering...' : `Re-run ${algorithm} Clustering`}
          </button>
        )}
      </div>

      {/* Filters */}
      <div className="saas-card p-4 flex flex-wrap items-end gap-3">
        <div>
          <label className="block text-[11px] font-medium text-gray-500 mb-1">Algorithm</label>
          <select
            className="saas-input py-1.5 text-xs"
            value={algorithm}
            onChange={(e) => setAlgorithm(e.target.value as 'DBSCAN' | 'KMEANS')}
          >
            <option value="DBSCAN">DBSCAN (Spatial Density)</option>
            <option value="KMEANS">K-Means (Centroid Zones)</option>
          </select>
        </div>
        <div>
          <label className="block text-[11px] font-medium text-gray-500 mb-1">Risk Category</label>
          <select
            className="saas-input py-1.5 text-xs"
            value={riskFilter}
            onChange={(e) => setRiskFilter(e.target.value)}
          >
            <option value="">All Risk Levels</option>
            <option value="Critical">Critical</option>
            <option value="High">High</option>
            <option value="Moderate">Moderate</option>
            <option value="Low">Low</option>
          </select>
        </div>
        <div>
          <label className="block text-[11px] font-medium text-gray-500 mb-1">Severity Filter</label>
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
      </div>

      {/* Map + Breakdown */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <div className="saas-card p-5 lg:col-span-2">
          <h2 className="text-sm font-bold text-gray-900 flex items-center gap-2 mb-3">
            <MapPin className="w-4 h-4 text-red-600" />
            Detected Hotspot Zones ({hotspots.length})
          </h2>
          <VijayawadaMap
            height="380px"
            hotspots={hotspots}
            layers={{
              congestion: false,
              hotspots: true,
              highRisk: false,
              incidents: false,
              predicted: false,
            }}
          />
        </div>

        <div className="saas-card p-5 space-y-4">
          <h2 className="text-sm font-bold text-gray-900 flex items-center gap-2">
            <ShieldAlert className="w-4 h-4 text-red-600" />
            Accident Severity Breakdown
          </h2>
          <p className="text-xs text-gray-500">
            Total filtered records: <strong>{analytics?.total_accidents ?? 0}</strong>
          </p>
          <div className="h-44">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics?.by_severity || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                <XAxis dataKey="severity" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" name="Accidents" fill="#DC2626" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <div className="space-y-1.5 text-xs">
            <p className="font-semibold text-gray-700">Top Accident Types</p>
            {(analytics?.by_type || []).slice(0, 4).map((t: any) => (
              <div key={t.accident_type} className="flex justify-between text-gray-600">
                <span>{t.accident_type}</span>
                <strong>{t.count}</strong>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Hotspot Table */}
      <div className="saas-card p-5">
        <h2 className="text-sm font-bold text-gray-900 mb-3">Hotspot Cluster Intelligence Table</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="border-b border-gray-200 text-gray-500 uppercase">
                <th className="py-2 pr-4">Cluster Name</th>
                <th className="py-2 pr-4">Algorithm</th>
                <th className="py-2 pr-4">Accidents</th>
                <th className="py-2 pr-4">Fatal / Severe</th>
                <th className="py-2 pr-4">Radius (m)</th>
                <th className="py-2 pr-4">Risk Score</th>
                <th className="py-2 pr-4">Risk Category</th>
                <th className="py-2 pr-4">Dominant Type</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {hotspots.map((h) => (
                <tr key={h.id}>
                  <td className="py-2.5 pr-4 font-semibold text-gray-900">{h.name}</td>
                  <td className="py-2.5 pr-4 font-mono">{h.algorithm}</td>
                  <td className="py-2.5 pr-4">{h.accident_count}</td>
                  <td className="py-2.5 pr-4">
                    <span className="text-red-700 font-semibold">{h.fatal_count}</span> / {h.severe_count}
                  </td>
                  <td className="py-2.5 pr-4">{h.radius_meters} m</td>
                  <td className="py-2.5 pr-4 font-semibold">{h.risk_score}</td>
                  <td className="py-2.5 pr-4"><StatusBadge label={h.risk_category} /></td>
                  <td className="py-2.5 pr-4 text-gray-600">{h.dominant_accident_type}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
