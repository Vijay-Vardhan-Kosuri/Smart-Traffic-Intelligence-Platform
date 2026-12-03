import React, { useEffect, useState } from 'react';
import { ClipboardList, Activity, Settings, Globe } from 'lucide-react';
import { apiClient, extractApiError } from '../../api/client';
import { useToast } from '../../context/ToastContext';
import { StatCard, StatusBadge, LoadingState } from '../../components/common/UIPrimitives';

export const AuditLogsPage: React.FC = () => {
  const { addToast } = useToast();
  const [logs, setLogs] = useState<any[]>([]);
  const [health, setHealth] = useState<any>(null);
  const [settingsList, setSettingsList] = useState<any[]>([]);
  const [apis, setApis] = useState<any[]>([]);
  const [moduleFilter, setModuleFilter] = useState('');
  const [loading, setLoading] = useState(true);

  const loadData = async () => {
    setLoading(true);
    try {
      const params: Record<string, string> = {};
      if (moduleFilter) params.module = moduleFilter;
      const [lRes, hRes, sRes, aRes] = await Promise.all([
        apiClient.get('/audit/logs/', { params }),
        apiClient.get('/audit/health/'),
        apiClient.get('/audit/settings/'),
        apiClient.get('/audit/api-configs/'),
      ]);
      setLogs(lRes.data.results || lRes.data || []);
      setHealth(hRes.data);
      setSettingsList(sRes.data || []);
      setApis(aRes.data || []);
    } catch (err) {
      addToast(extractApiError(err), 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [moduleFilter]);

  const toggleApi = async (apiObj: any) => {
    try {
      await apiClient.patch(`/audit/api-configs/${apiObj.id}/`, {
        is_enabled: !apiObj.is_enabled,
      });
      addToast(`Updated ${apiObj.name}`, 'info');
      loadData();
    } catch (err) {
      addToast(extractApiError(err), 'error');
    }
  };

  if (loading && !health) return <LoadingState label="Loading audit telemetry & system health..." />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-gray-900">Super Admin: System Audit Logs & Health</h1>
        <p className="text-xs text-gray-500 mt-0.5">
          Monitor platform logins, dataset uploads, ML training/approvals, RBAC mutations, and infrastructure health.
        </p>
      </div>

      {/* System Health Cards */}
      {health && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard
            title="Platform Status"
            value={health.status.toUpperCase()}
            subtitle={`DB Engine: ${health.database?.engine} (${health.database?.connected ? 'Connected' : 'Error'})`}
            icon={<Activity className="w-5 h-5" />}
            accent="teal"
          />
          <StatCard
            title="CPU & Memory"
            value={`${health.cpu_percent}% / ${health.memory_percent}%`}
            subtitle="Host runtime utilization"
            icon={<Activity className="w-5 h-5" />}
            accent="slate"
          />
          <StatCard
            title="Active Users & ML"
            value={`${health.active_users} users`}
            subtitle={`${health.active_ml_models} active deployed models`}
            icon={<Settings className="w-5 h-5" />}
            accent="teal"
          />
          <StatCard
            title="Total Audit Events"
            value={health.total_audit_events}
            subtitle={`${health.total_datasets} datasets tracked`}
            icon={<ClipboardList className="w-5 h-5" />}
            accent="amber"
          />
        </div>
      )}

      {/* System Settings & API Configs */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="saas-card p-5">
          <h2 className="text-sm font-bold text-gray-900 flex items-center gap-2 mb-3">
            <Settings className="w-4 h-4 text-teal-700" /> System Settings
          </h2>
          <div className="space-y-2 text-xs">
            {settingsList.map((s) => (
              <div key={s.id} className="p-3 rounded-lg bg-[#F7F7F5] border border-gray-200 flex items-center justify-between">
                <div>
                  <p className="font-mono font-semibold text-gray-900">{s.key}</p>
                  <p className="text-[11px] text-gray-500">{s.description}</p>
                </div>
                <span className="font-mono px-2 py-1 rounded bg-white border border-gray-200 font-bold text-teal-800">
                  {s.value}
                </span>
              </div>
            ))}
          </div>
        </div>

        <div className="saas-card p-5">
          <h2 className="text-sm font-bold text-gray-900 flex items-center gap-2 mb-3">
            <Globe className="w-4 h-4 text-teal-700" /> External Data Source Integrations
          </h2>
          <div className="space-y-2 text-xs">
            {apis.map((a) => (
              <div key={a.id} className="p-3 rounded-lg bg-[#F7F7F5] border border-gray-200 flex items-center justify-between gap-3">
                <div>
                  <p className="font-semibold text-gray-900">{a.name}</p>
                  <p className="text-[11px] text-gray-500">{a.notes}</p>
                </div>
                <button
                  onClick={() => toggleApi(a)}
                  className="btn-secondary text-[11px] py-1 px-2.5 shrink-0"
                >
                  {a.is_enabled ? 'Enabled' : 'Disabled'}
                </button>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Audit Log Table */}
      <div className="saas-card p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <h2 className="text-sm font-bold text-gray-900 flex items-center gap-2">
            <ClipboardList className="w-4 h-4 text-teal-700" /> Activity & Security Audit Trail
          </h2>
          <select
            className="saas-input w-48 py-1.5 text-xs"
            value={moduleFilter}
            onChange={(e) => setModuleFilter(e.target.value)}
          >
            <option value="">All Modules</option>
            <option value="accounts">Accounts & RBAC</option>
            <option value="datasets">Datasets</option>
            <option value="ml_models">ML Models</option>
            <option value="alerts">Alerts & Incidents</option>
            <option value="reports">Reports</option>
            <option value="geospatial">Geospatial & Cities</option>
            <option value="system">System</option>
          </select>
        </div>

        <div className="overflow-x-auto max-h-96 overflow-y-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="border-b border-gray-200 text-gray-500 uppercase">
                <th className="py-2 pr-4">Timestamp</th>
                <th className="py-2 pr-4">Actor</th>
                <th className="py-2 pr-4">Role</th>
                <th className="py-2 pr-4">Action</th>
                <th className="py-2 pr-4">Module</th>
                <th className="py-2 pr-4">Description</th>
                <th className="py-2 pr-4">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {logs.map((log) => (
                <tr key={log.id}>
                  <td className="py-2 pr-4 font-mono whitespace-nowrap">
                    {new Date(log.created_at).toLocaleString()}
                  </td>
                  <td className="py-2 pr-4 font-semibold text-gray-900">{log.actor_username || 'system'}</td>
                  <td className="py-2 pr-4 font-mono text-[11px]">{log.actor_role || '--'}</td>
                  <td className="py-2 pr-4 font-mono text-teal-800">{log.action_type}</td>
                  <td className="py-2 pr-4">{log.module}</td>
                  <td className="py-2 pr-4 text-gray-700">{log.description}</td>
                  <td className="py-2 pr-4"><StatusBadge label={log.status} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
