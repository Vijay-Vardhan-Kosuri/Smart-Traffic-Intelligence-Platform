import React, { useEffect, useState } from 'react';
import { Cpu, Play, CheckCircle2, Send, PowerOff } from 'lucide-react';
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

export const MLManagementPage: React.FC = () => {
  const { hasPermission } = useAuth();
  const { addToast } = useToast();

  const [versions, setVersions] = useState<any[]>([]);
  const [predLogs, setPredLogs] = useState<any[]>([]);
  const [selectedVer, setSelectedVer] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  const [taskType, setTaskType] = useState('congestion_regression');
  const [algorithm, setAlgorithm] = useState('xgboost_regressor');
  const [training, setTraining] = useState(false);

  const loadModels = async () => {
    setLoading(true);
    try {
      const [vRes, logRes] = await Promise.all([
        apiClient.get('/ml/versions/'),
        apiClient.get('/ml/prediction-logs/'),
      ]);
      const list = vRes.data.results || vRes.data || [];
      setVersions(list);
      setPredLogs(logRes.data.results || logRes.data || []);
      if (list.length > 0 && !selectedVer) {
        setSelectedVer(list[0]);
      }
    } catch (err) {
      addToast(extractApiError(err), 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadModels();
  }, []);

  const algorithmOptions: Record<string, { value: string; label: string }[]> = {
    congestion_regression: [
      { value: 'xgboost_regressor', label: 'XGBoost Regressor' },
      { value: 'random_forest_regressor', label: 'Random Forest Regressor' },
    ],
    accident_classification: [
      { value: 'xgboost_classifier', label: 'XGBoost Classifier' },
      { value: 'random_forest_classifier', label: 'Random Forest Classifier' },
      { value: 'logistic_regression', label: 'Logistic Regression' },
    ],
    peak_forecasting: [
      { value: 'sarimax_forecast', label: 'Statsmodels Seasonal Holt-Winters' },
    ],
  };

  const handleTaskChange = (newTask: string) => {
    setTaskType(newTask);
    setAlgorithm(algorithmOptions[newTask][0].value);
  };

  const trainModel = async (e: React.FormEvent) => {
    e.preventDefault();
    setTraining(true);
    try {
      const res = await apiClient.post('/ml/train/', {
        task_type: taskType,
        algorithm,
      });
      addToast(`Trained ${res.data.model_name} (${res.data.version_tag})!`, 'success');
      await loadModels();
      setSelectedVer(res.data);
    } catch (err) {
      addToast(extractApiError(err, 'Model training failed'), 'error');
    } finally {
      setTraining(false);
    }
  };

  const submitForApproval = async (id: number) => {
    try {
      await apiClient.post(`/ml/versions/${id}/submit/`);
      addToast('Model submitted to Super Admin for approval.', 'info');
      loadModels();
    } catch (err) {
      addToast(extractApiError(err), 'error');
    }
  };

  const approveActivate = async (id: number) => {
    try {
      await apiClient.post(`/ml/versions/${id}/approve_activate/`);
      addToast('Model approved and activated in production!', 'success');
      loadModels();
    } catch (err) {
      addToast(extractApiError(err), 'error');
    }
  };

  const deactivateModel = async (id: number) => {
    try {
      await apiClient.post(`/ml/versions/${id}/deactivate/`);
      addToast('Model deactivated.', 'info');
      loadModels();
    } catch (err) {
      addToast(extractApiError(err), 'error');
    }
  };

  if (loading && versions.length === 0) {
    return <LoadingState label="Loading ML models, metrics, and training history..." />;
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-gray-900">ML Model Lab & Governance</h1>
        <p className="text-xs text-gray-500 mt-0.5">
          Train regression, classification, and forecasting models with strict chronological splits. Data Scientists submit models; Super Admins approve & activate production deployments.
        </p>
      </div>

      {/* Training Form */}
      {hasPermission('ml.train') && (
        <form onSubmit={trainModel} className="saas-card p-5 flex flex-wrap items-end gap-4">
          <div className="w-64">
            <label className="block text-xs font-semibold text-gray-700 mb-1">ML Task</label>
            <select
              className="saas-input text-xs"
              value={taskType}
              onChange={(e) => handleTaskChange(e.target.value)}
            >
              <option value="congestion_regression">Traffic Congestion Regression</option>
              <option value="accident_classification">Accident Risk Classification</option>
              <option value="peak_forecasting">Peak Traffic Time-Series Forecasting</option>
            </select>
          </div>

          <div className="w-64">
            <label className="block text-xs font-semibold text-gray-700 mb-1">Algorithm</label>
            <select
              className="saas-input text-xs"
              value={algorithm}
              onChange={(e) => setAlgorithm(e.target.value)}
            >
              {algorithmOptions[taskType].map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <button type="submit" disabled={training} className="btn-primary text-xs py-2.5">
            <Play className="w-3.5 h-3.5" />
            {training ? 'Training Pipeline...' : 'Train New Model Version'}
          </button>
        </form>
      )}

      {/* Model Comparison Table */}
      <div className="saas-card p-5">
        <h2 className="text-sm font-bold text-gray-900 flex items-center gap-2 mb-3">
          <Cpu className="w-4 h-4 text-teal-700" /> Model Versions & Chronological Validation Comparison
        </h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="border-b border-gray-200 text-gray-500 uppercase">
                <th className="py-2 pr-4">Model</th>
                <th className="py-2 pr-4">Ver</th>
                <th className="py-2 pr-4">Split (Train/Test)</th>
                <th className="py-2 pr-4">Evaluation Metrics</th>
                <th className="py-2 pr-4">Approval</th>
                <th className="py-2 pr-4">Active</th>
                <th className="py-2 pr-4">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {versions.map((v) => (
                <tr
                  key={v.id}
                  onClick={() => setSelectedVer(v)}
                  className={`cursor-pointer hover:bg-gray-50 ${
                    selectedVer?.id === v.id ? 'bg-teal-50/50' : ''
                  }`}
                >
                  <td className="py-2.5 pr-4">
                    <p className="font-semibold text-gray-900">{v.model_name}</p>
                    <p className="text-[11px] font-mono text-gray-500">{v.algorithm}</p>
                  </td>
                  <td className="py-2.5 pr-4 font-mono font-bold text-teal-800">{v.version_tag}</td>
                  <td className="py-2.5 pr-4 text-gray-600">
                    {v.train_rows} / {v.test_rows}
                  </td>
                  <td className="py-2.5 pr-4 font-mono text-[11px] text-gray-800">
                    {Object.entries(v.metrics_json || {})
                      .filter(([k]) => k !== 'confusion_matrix')
                      .map(([k, val]) => `${k.toUpperCase()}=${val}`)
                      .join(' · ')}
                  </td>
                  <td className="py-2.5 pr-4"><StatusBadge label={v.approval_status} /></td>
                  <td className="py-2.5 pr-4">
                    {v.is_active ? <StatusBadge label="active" /> : <span className="text-gray-400">Standby</span>}
                  </td>
                  <td className="py-2.5 pr-4 space-x-1.5" onClick={(e) => e.stopPropagation()}>
                    {hasPermission('ml.train') && v.approval_status === 'draft' && (
                      <button
                        onClick={() => submitForApproval(v.id)}
                        className="btn-secondary text-[11px] py-1 px-2"
                      >
                        <Send className="w-3 h-3" /> Submit
                      </button>
                    )}
                    {hasPermission('ml.approve') && !v.is_active && (
                      <button
                        onClick={() => approveActivate(v.id)}
                        className="btn-primary text-[11px] py-1 px-2"
                      >
                        <CheckCircle2 className="w-3 h-3" /> Approve & Activate
                      </button>
                    )}
                    {hasPermission('ml.approve') && v.is_active && (
                      <button
                        onClick={() => deactivateModel(v.id)}
                        className="btn-secondary text-[11px] py-1 px-2 text-red-700"
                      >
                        <PowerOff className="w-3 h-3" /> Deactivate
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Selected Model Diagnostics: Feature Importance & Confusion Matrix */}
      {selectedVer && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          <div className="saas-card p-5">
            <h3 className="text-sm font-bold text-gray-900 mb-1">
              Feature Importance · {selectedVer.model_name} ({selectedVer.version_tag})
            </h3>
            <p className="text-xs text-gray-500 mb-3">{selectedVer.split_strategy}</p>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={selectedVer.feature_importance_json || []}
                  layout="vertical"
                  margin={{ left: 40 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                  <XAxis type="number" tick={{ fontSize: 11 }} />
                  <YAxis type="category" dataKey="feature" tick={{ fontSize: 10 }} width={140} />
                  <Tooltip />
                  <Bar dataKey="importance" name="Normalized Weight" fill="#0F766E" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="saas-card p-5 space-y-4">
            <h3 className="text-sm font-bold text-gray-900">
              Training Telemetry & Confusion Matrix
            </h3>
            {selectedVer.metrics_json?.confusion_matrix && (
              <div>
                <p className="text-xs font-semibold text-gray-700 mb-2">
                  Test Holdout Confusion Matrix (Rows=Actual, Cols=Predicted)
                </p>
                <div className="grid grid-cols-2 gap-2 max-w-xs text-center text-xs">
                  <div className="p-3 rounded bg-emerald-50 border border-emerald-200">
                    <p className="text-gray-500">TN (Low→Low)</p>
                    <p className="text-lg font-bold text-emerald-800">
                      {selectedVer.metrics_json.confusion_matrix[0][0]}
                    </p>
                  </div>
                  <div className="p-3 rounded bg-amber-50 border border-amber-200">
                    <p className="text-gray-500">FP (Low→High)</p>
                    <p className="text-lg font-bold text-amber-800">
                      {selectedVer.metrics_json.confusion_matrix[0][1]}
                    </p>
                  </div>
                  <div className="p-3 rounded bg-orange-50 border border-orange-200">
                    <p className="text-gray-500">FN (High→Low)</p>
                    <p className="text-lg font-bold text-orange-800">
                      {selectedVer.metrics_json.confusion_matrix[1][0]}
                    </p>
                  </div>
                  <div className="p-3 rounded bg-teal-50 border border-teal-200">
                    <p className="text-gray-500">TP (High→High)</p>
                    <p className="text-lg font-bold text-teal-800">
                      {selectedVer.metrics_json.confusion_matrix[1][1]}
                    </p>
                  </div>
                </div>
              </div>
            )}

            <div className="space-y-2 text-xs">
              <p className="font-semibold text-gray-700">Training Execution Records</p>
              {(selectedVer.training_records || []).map((rec: any) => (
                <div key={rec.id} className="p-3 rounded-lg bg-[#F7F7F5] border border-gray-200">
                  <p className="font-mono text-[11px] text-gray-800">{rec.log_text}</p>
                  <p className="text-[11px] text-gray-500 mt-1">
                    Duration: {rec.duration_seconds}s · Triggered by {rec.triggered_by_name || 'system'}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Prediction Logs */}
      <div className="saas-card p-5">
        <h2 className="text-sm font-bold text-gray-900 mb-3">Recent Inference Logs ({predLogs.length})</h2>
        <div className="overflow-x-auto max-h-56 overflow-y-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="border-b border-gray-200 text-gray-500 uppercase">
                <th className="py-2 pr-4">Timestamp</th>
                <th className="py-2 pr-4">Model</th>
                <th className="py-2 pr-4">Task</th>
                <th className="py-2 pr-4">User</th>
                <th className="py-2 pr-4">Output Summary</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {predLogs.slice(0, 15).map((log) => (
                <tr key={log.id}>
                  <td className="py-2 pr-4 font-mono">{new Date(log.created_at).toLocaleString()}</td>
                  <td className="py-2 pr-4 font-medium">{log.model_name} ({log.version_tag})</td>
                  <td className="py-2 pr-4">{log.task_type}</td>
                  <td className="py-2 pr-4">{log.requested_by_name || 'Anonymous'}</td>
                  <td className="py-2 pr-4 font-mono text-[11px] text-gray-600">
                    {log.output_payload_json?.congestion_category ||
                      log.output_payload_json?.risk_category ||
                      '--'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
