import React, { useEffect, useState, useCallback } from 'react';
import { TrendingUp, Clock, Calendar } from 'lucide-react';
import {
  ResponsiveContainer,
  ComposedChart,
  Area,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts';
import { apiClient, extractApiError } from '../../api/client';
import { useToast } from '../../context/ToastContext';
import { DataSourceBadge, LoadingState } from '../../components/common/UIPrimitives';
import type { RoadSegment } from '../../types';

export const PeakForecastingPage: React.FC = () => {
  const { addToast } = useToast();
  const [segments, setSegments] = useState<RoadSegment[]>([]);
  const [segmentId, setSegmentId] = useState('');
  const [horizon, setHorizon] = useState<'hourly' | 'daily' | 'weekly'>('hourly');
  const [loading, setLoading] = useState(true);
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    apiClient.get('/geo/segments/').then((res) => setSegments(res.data || []));
  }, []);

  const loadForecast = useCallback(async () => {
    setLoading(true);
    try {
      const params: Record<string, string> = { horizon };
      if (segmentId) params.road_segment_id = segmentId;
      const res = await apiClient.get('/predictions/peak-forecast/', { params });
      setData(res.data);
    } catch (err) {
      addToast(extractApiError(err, 'Failed to load peak forecast'), 'error');
    } finally {
      setLoading(false);
    }
  }, [horizon, segmentId, addToast]);

  useEffect(() => {
    loadForecast();
  }, [loadForecast]);

  if (loading && !data) {
    return <LoadingState label="Generating seasonal traffic volume forecasts..." />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-gray-900">Peak Traffic Time-Series Forecasting</h1>
          <p className="text-xs text-gray-500 mt-0.5">
            Hourly, daily, and weekly traffic volume forecasts with 95% confidence intervals and weekday vs. weekend profiles.
          </p>
        </div>
        <DataSourceBadge isPrediction />
      </div>

      {/* Controls */}
      <div className="saas-card p-4 flex flex-wrap items-end gap-4">
        <div className="w-64">
          <label className="block text-[11px] font-medium text-gray-500 mb-1">Road Segment Scope</label>
          <select
            className="saas-input py-1.5 text-xs"
            value={segmentId}
            onChange={(e) => setSegmentId(e.target.value)}
          >
            <option value="">All Vijayawada Corridors (City Avg)</option>
            {segments.map((s) => (
              <option key={s.id} value={s.id}>
                {s.code} · {s.name}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-[11px] font-medium text-gray-500 mb-1">Forecast Horizon</label>
          <div className="inline-flex rounded-lg border border-gray-200 overflow-hidden bg-gray-50">
            {(['hourly', 'daily', 'weekly'] as const).map((h) => (
              <button
                key={h}
                type="button"
                onClick={() => setHorizon(h)}
                className={`px-3 py-1.5 text-xs font-semibold capitalize ${
                  horizon === h ? 'bg-teal-700 text-white' : 'text-gray-700 hover:bg-gray-100'
                }`}
              >
                {h}
              </button>
            ))}
          </div>
        </div>

        {data?.model_available && (
          <div className="text-xs text-gray-500 ml-auto">
            Active Model: <strong className="text-gray-800">{data.model_name}</strong> ({data.model_version}) ·{' '}
            RMSE {data.metrics?.rmse} · MAPE {data.metrics?.mape}%
          </div>
        )}
      </div>

      {/* Peak Hours & Holiday Summary */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="saas-card p-4">
          <p className="text-xs font-medium text-gray-500 flex items-center gap-1.5">
            <Clock className="w-3.5 h-3.5 text-amber-600" /> Predicted Peak Windows
          </p>
          <p className="text-lg font-bold text-gray-900 mt-1.5">
            {(data?.peak_hours || []).map((p: any) => p.hour).join(' · ')}
          </p>
          <p className="text-xs text-gray-500 mt-1">
            Highest diurnal commuter surge periods
          </p>
        </div>

        <div className="saas-card p-4">
          <p className="text-xs font-medium text-gray-500 flex items-center gap-1.5">
            <Calendar className="w-3.5 h-3.5 text-teal-700" /> Regular vs Holiday Demand
          </p>
          <p className="text-lg font-bold text-gray-900 mt-1.5">
            {data?.holiday_comparison?.regular_avg_volume ?? 0} vs{' '}
            {data?.holiday_comparison?.holiday_avg_volume ?? 0} veh/hr
          </p>
          <p className="text-xs text-gray-500 mt-1">
            Regular congestion {data?.holiday_comparison?.regular_avg_congestion ?? 0}% vs Holiday{' '}
            {data?.holiday_comparison?.holiday_avg_congestion ?? 0}%
          </p>
        </div>

        <div className="saas-card p-4">
          <p className="text-xs font-medium text-gray-500 flex items-center gap-1.5">
            <TrendingUp className="w-3.5 h-3.5 text-teal-700" /> Forecast Model Status
          </p>
          <p className="text-lg font-bold text-teal-800 mt-1.5">
            {data?.model_available ? 'Statsmodels Active' : 'Model Not Deployed'}
          </p>
          <p className="text-xs text-gray-500 mt-1">
            Includes 95% upper/lower prediction confidence intervals
          </p>
        </div>
      </div>

      {/* Forecast Chart */}
      {data?.model_available ? (
        <div className="saas-card p-5">
          <h2 className="text-sm font-bold text-gray-900 mb-3">
            Forecasted Traffic Volume with 95% Confidence Interval ({horizon})
          </h2>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={data.forecast || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                <XAxis dataKey="label" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Area
                  type="monotone"
                  dataKey="upper_ci"
                  name="Upper 95% CI"
                  stroke="none"
                  fill="#CCFBF1"
                />
                <Area
                  type="monotone"
                  dataKey="lower_ci"
                  name="Lower 95% CI"
                  stroke="none"
                  fill="#FFFFFF"
                />
                <Line
                  type="monotone"
                  dataKey="predicted_volume"
                  name="Predicted Volume (veh/hr)"
                  stroke="#0F766E"
                  strokeWidth={2.5}
                  dot={false}
                />
                {horizon === 'hourly' && (
                  <Line
                    type="monotone"
                    dataKey="historical_baseline"
                    name="Historical Avg Baseline"
                    stroke="#D97706"
                    strokeDasharray="5 5"
                    strokeWidth={2}
                    dot={false}
                  />
                )}
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </div>
      ) : (
        <div className="saas-card p-6 text-sm text-amber-800 bg-amber-50 border-amber-200">
          {data?.message}
        </div>
      )}

      {/* Weekday vs Weekend */}
      <div className="saas-card p-5">
        <h2 className="text-sm font-bold text-gray-900 mb-3">
          Weekday vs. Weekend Hourly Volume Comparison
        </h2>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={data?.weekday_vs_weekend || []}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
              <XAxis dataKey="hour" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend />
              <Bar dataKey="weekday_volume" name="Weekday Volume" fill="#0F766E" radius={[3, 3, 0, 0]} />
              <Bar dataKey="weekend_volume" name="Weekend Volume" fill="#D97706" radius={[3, 3, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
};
