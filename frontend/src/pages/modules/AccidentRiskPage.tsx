import React, { useEffect, useState } from 'react';
import { ShieldAlert, AlertTriangle } from 'lucide-react';
import { apiClient, extractApiError } from '../../api/client';
import { useToast } from '../../context/ToastContext';
import { DataSourceBadge, StatusBadge } from '../../components/common/UIPrimitives';
import type { RoadSegment } from '../../types';

export const AccidentRiskPage: React.FC = () => {
  const { addToast } = useToast();
  const [segments, setSegments] = useState<RoadSegment[]>([]);
  const [segmentId, setSegmentId] = useState('');
  const [targetDate, setTargetDate] = useState(new Date().toISOString().slice(0, 10));
  const [targetTime, setTargetTime] = useState('20:00');
  const [weather, setWeather] = useState('Clear');
  const [trafficVolume, setTrafficVolume] = useState('2200');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any>(null);

  useEffect(() => {
    apiClient.get('/geo/segments/').then((res) => {
      const list = res.data || [];
      setSegments(list);
      if (list.length > 0) setSegmentId(String(list[0].id));
    });
  }, []);

  const runRisk = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await apiClient.post('/predictions/accident-risk/', {
        road_segment_id: Number(segmentId),
        target_datetime: `${targetDate}T${targetTime}:00`,
        weather_condition: weather,
        traffic_volume: trafficVolume ? Number(trafficVolume) : undefined,
      });
      setResult(res.data);
      addToast('Accident risk classification completed.', 'success');
    } catch (err) {
      addToast(extractApiError(err, 'Risk classification failed'), 'error');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-gray-900">Accident Risk Classification</h1>
          <p className="text-xs text-gray-500 mt-0.5">
            Predict road-segment accident risk score, probability, and contributing factors using Logistic Regression / RF / XGBoost.
          </p>
        </div>
        <DataSourceBadge isPrediction />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <form onSubmit={runRisk} className="saas-card p-5 space-y-4">
          <h2 className="text-sm font-bold text-gray-900 flex items-center gap-2">
            <ShieldAlert className="w-4 h-4 text-red-600" /> Risk Scenario Inputs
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
              <label className="block text-xs font-semibold text-gray-700 mb-1">Date</label>
              <input
                type="date"
                className="saas-input"
                value={targetDate}
                onChange={(e) => setTargetDate(e.target.value)}
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Time</label>
              <input
                type="time"
                className="saas-input"
                value={targetTime}
                onChange={(e) => setTargetTime(e.target.value)}
              />
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-gray-700 mb-1">Weather</label>
            <select className="saas-input" value={weather} onChange={(e) => setWeather(e.target.value)}>
              <option value="Clear">Clear</option>
              <option value="Cloudy">Cloudy</option>
              <option value="Rain">Rain</option>
              <option value="Fog">Fog</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-gray-700 mb-1">
              Estimated Traffic Volume (veh/hr)
            </label>
            <input
              type="number"
              className="saas-input"
              value={trafficVolume}
              onChange={(e) => setTrafficVolume(e.target.value)}
            />
          </div>
          <button type="submit" disabled={loading} className="btn-primary w-full py-2.5">
            {loading ? 'Classifying...' : 'Evaluate Accident Risk'}
          </button>
        </form>

        <div className="lg:col-span-2 space-y-5">
          {!result ? (
            <div className="saas-card p-10 text-center text-gray-500 text-sm">
              Choose corridor conditions and click <strong>Evaluate Accident Risk</strong> to score
              accident probability and inspect high-risk corridors.
            </div>
          ) : (
            <>
              <div className="saas-card p-5 space-y-4">
                <div className="flex items-center justify-between flex-wrap gap-2 pb-3 border-b border-gray-200">
                  <div>
                    <h3 className="text-base font-bold text-gray-900">{result.road_segment_name}</h3>
                    <p className="text-xs text-gray-500">
                      Classifier: <strong>{result.model_name}</strong> ({result.model_version})
                    </p>
                  </div>
                  <StatusBadge label={result.risk_category} />
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div className="p-4 rounded-xl bg-[#F7F7F5] border border-gray-200">
                    <p className="text-xs text-gray-500">Predicted Risk Score</p>
                    <p className="text-2xl font-bold text-red-700 mt-1">{result.risk_score} / 100</p>
                  </div>
                  <div className="p-4 rounded-xl bg-[#F7F7F5] border border-gray-200">
                    <p className="text-xs text-gray-500">Predicted Accident Probability</p>
                    <p className="text-2xl font-bold text-gray-900 mt-1">
                      {(result.accident_probability * 100).toFixed(1)}%
                    </p>
                  </div>
                </div>

                <div>
                  <p className="text-xs font-semibold text-gray-700 mb-2">
                    Important Contributing Factors
                  </p>
                  <ul className="space-y-1.5">
                    {(result.contributing_factors || []).map((f: string, idx: number) => (
                      <li
                        key={idx}
                        className="text-xs text-gray-700 flex items-center gap-2 bg-amber-50/70 border border-amber-200 px-3 py-1.5 rounded-lg"
                      >
                        <AlertTriangle className="w-3.5 h-3.5 text-amber-600 shrink-0" />
                        <span>{f}</span>
                      </li>
                    ))}
                  </ul>
                </div>
                <p className="text-[11px] text-gray-500">{result.disclaimer}</p>
              </div>

              <div className="saas-card p-5">
                <h3 className="text-sm font-bold text-gray-900 mb-3">
                  Vijayawada Corridor Risk Ranking (Model Output)
                </h3>
                <div className="overflow-x-auto max-h-72 overflow-y-auto">
                  <table className="w-full text-left text-xs border-collapse">
                    <thead>
                      <tr className="border-b border-gray-200 text-gray-500 uppercase">
                        <th className="py-2 pr-4">Code</th>
                        <th className="py-2 pr-4">Corridor</th>
                        <th className="py-2 pr-4">Risk Score</th>
                        <th className="py-2 pr-4">Probability</th>
                        <th className="py-2 pr-4">Category</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-100">
                      {(result.corridor_risk_ranking || []).map((row: any) => (
                        <tr key={row.road_segment_id}>
                          <td className="py-2 pr-4 font-mono">{row.code}</td>
                          <td className="py-2 pr-4 font-medium text-gray-900">{row.name}</td>
                          <td className="py-2 pr-4 font-semibold">{row.risk_score}</td>
                          <td className="py-2 pr-4">{(row.accident_probability * 100).toFixed(1)}%</td>
                          <td className="py-2 pr-4"><StatusBadge label={row.risk_category} /></td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
};
