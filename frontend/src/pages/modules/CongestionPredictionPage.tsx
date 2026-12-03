import React, { useEffect, useState } from 'react';
import { Gauge, Cpu, Clock } from 'lucide-react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from 'recharts';
import { apiClient, extractApiError } from '../../api/client';
import { useToast } from '../../context/ToastContext';
import { DataSourceBadge, StatusBadge } from '../../components/common/UIPrimitives';
import type { RoadSegment } from '../../types';

export const CongestionPredictionPage: React.FC = () => {
  const { addToast } = useToast();
  const [segments, setSegments] = useState<RoadSegment[]>([]);
  const [segmentId, setSegmentId] = useState<string>('');
  const [targetDate, setTargetDate] = useState<string>(new Date().toISOString().slice(0, 10));
  const [targetTime, setTargetTime] = useState<string>('18:00');
  const [weather, setWeather] = useState<string>('Clear');
  const [isHoliday, setIsHoliday] = useState<boolean>(false);
  const [loading, setLoading] = useState<boolean>(false);
  const [prediction, setPrediction] = useState<any>(null);

  useEffect(() => {
    apiClient.get('/geo/segments/').then((res) => {
      const list = res.data || [];
      setSegments(list);
      if (list.length > 0) setSegmentId(String(list[0].id));
    });
  }, []);

  const runPredict = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!segmentId) return;
    setLoading(true);
    try {
      const res = await apiClient.post('/predictions/congestion/', {
        road_segment_id: Number(segmentId),
        target_datetime: `${targetDate}T${targetTime}:00`,
        weather_condition: weather,
        is_holiday: isHoliday,
      });
      setPrediction(res.data);
      addToast('Congestion prediction generated via active ML model.', 'success');
    } catch (err) {
      addToast(extractApiError(err, 'Prediction failed'), 'error');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-gray-900">ML Traffic Congestion Prediction</h1>
          <p className="text-xs text-gray-500 mt-0.5">
            Predict expected vehicle volume, speed, and congestion category using active Random Forest / XGBoost models.
          </p>
        </div>
        <DataSourceBadge isPrediction />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <form onSubmit={runPredict} className="saas-card p-5 space-y-4">
          <h2 className="text-sm font-bold text-gray-900 flex items-center gap-2">
            <Cpu className="w-4 h-4 text-teal-700" /> Prediction Parameters
          </h2>

          <div>
            <label className="block text-xs font-semibold text-gray-700 mb-1">Road Segment</label>
            <select
              className="saas-input"
              value={segmentId}
              onChange={(e) => setSegmentId(e.target.value)}
            >
              {segments.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.code} · {s.name}
                </option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Target Date</label>
              <input
                type="date"
                className="saas-input"
                value={targetDate}
                onChange={(e) => setTargetDate(e.target.value)}
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Time (IST)</label>
              <input
                type="time"
                className="saas-input"
                value={targetTime}
                onChange={(e) => setTargetTime(e.target.value)}
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-gray-700 mb-1">Weather Condition</label>
            <select
              className="saas-input"
              value={weather}
              onChange={(e) => setWeather(e.target.value)}
            >
              <option value="Clear">Clear</option>
              <option value="Cloudy">Cloudy</option>
              <option value="Rain">Rain</option>
              <option value="Fog">Fog</option>
            </select>
          </div>

          <label className="flex items-center gap-2 text-xs text-gray-700 cursor-pointer">
            <input
              type="checkbox"
              checked={isHoliday}
              onChange={(e) => setIsHoliday(e.target.checked)}
              className="rounded border-gray-300 text-teal-700"
            />
            Public Holiday / Special Event
          </label>

          <button type="submit" disabled={loading} className="btn-primary w-full py-2.5">
            {loading ? 'Running Inference...' : 'Predict Traffic Congestion'}
          </button>
        </form>

        <div className="lg:col-span-2 space-y-5">
          {!prediction ? (
            <div className="saas-card p-10 text-center text-gray-500 text-sm">
              Select a Vijayawada corridor, date, time, and weather profile, then click{' '}
              <strong>Predict Traffic Congestion</strong> to run model inference.
            </div>
          ) : (
            <>
              <div className="saas-card p-5">
                <div className="flex items-center justify-between flex-wrap gap-2 pb-3 border-b border-gray-200">
                  <div>
                    <h3 className="text-base font-bold text-gray-900">
                      {prediction.road_segment_name}
                    </h3>
                    <p className="text-xs text-gray-500">
                      Model: <strong>{prediction.model_name}</strong> ({prediction.model_version})
                    </p>
                  </div>
                  <StatusBadge label={prediction.congestion_category} />
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mt-4">
                  <div className="p-4 rounded-xl bg-[#F7F7F5] border border-gray-200">
                    <p className="text-xs text-gray-500">Predicted Congestion</p>
                    <p className="text-2xl font-bold text-teal-800 mt-1">
                      {prediction.congestion_pct}%
                    </p>
                  </div>
                  <div className="p-4 rounded-xl bg-[#F7F7F5] border border-gray-200">
                    <p className="text-xs text-gray-500">Expected Traffic Volume</p>
                    <p className="text-2xl font-bold text-gray-900 mt-1">
                      {prediction.expected_volume} veh/hr
                    </p>
                  </div>
                  <div className="p-4 rounded-xl bg-[#F7F7F5] border border-gray-200">
                    <p className="text-xs text-gray-500">Expected Avg Speed</p>
                    <p className="text-2xl font-bold text-gray-900 mt-1">
                      {prediction.expected_speed_kmph} km/h
                    </p>
                  </div>
                </div>
                <p className="text-[11px] text-gray-500 mt-3">{prediction.disclaimer}</p>
              </div>

              <div className="saas-card p-5">
                <h3 className="text-sm font-bold text-gray-900 flex items-center gap-2 mb-3">
                  <Clock className="w-4 h-4 text-teal-700" /> 24-Hour Predicted Congestion Curve
                </h3>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={prediction.hourly_curve || []}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                      <XAxis dataKey="hour" tick={{ fontSize: 11 }} />
                      <YAxis tick={{ fontSize: 11 }} unit="%" />
                      <Tooltip />
                      <Area
                        type="monotone"
                        dataKey="congestion_pct"
                        name="Predicted Congestion %"
                        stroke="#0F766E"
                        fill="#CCFBF1"
                        strokeWidth={2}
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
};
