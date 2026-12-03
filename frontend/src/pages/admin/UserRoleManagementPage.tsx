import React, { useEffect, useState } from 'react';
import { Users, Shield, MapPin, UserPlus, Trash2 } from 'lucide-react';
import { apiClient, extractApiError } from '../../api/client';
import { useToast } from '../../context/ToastContext';
import { StatusBadge, LoadingState } from '../../components/common/UIPrimitives';

export const UserRoleManagementPage: React.FC = () => {
  const { addToast } = useToast();
  const [users, setUsers] = useState<any[]>([]);
  const [roles, setRoles] = useState<any[]>([]);
  const [permissions, setPermissions] = useState<any[]>([]);
  const [cities, setCities] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  // Create user form
  const [username, setUsername] = useState('');
  const [email, setEmail] = useState('');
  const [fullName, setFullName] = useState('');
  const [password, setPassword] = useState('');
  const [roleId, setRoleId] = useState('');
  const [zone, setZone] = useState('Central Zone');

  // City form
  const [cityName, setCityName] = useState('');
  const [cityState, setCityState] = useState('Andhra Pradesh');
  const [cityLat, setCityLat] = useState('16.9891');
  const [cityLng, setCityLng] = useState('82.2475');

  const loadAll = async () => {
    setLoading(true);
    try {
      const [uRes, rRes, pRes, cRes] = await Promise.all([
        apiClient.get('/auth/users/'),
        apiClient.get('/auth/roles/'),
        apiClient.get('/auth/permissions/'),
        apiClient.get('/geo/cities/'),
      ]);
      setUsers(uRes.data.results || uRes.data || []);
      const rList = rRes.data || [];
      setRoles(rList);
      if (rList.length && !roleId) setRoleId(String(rList[rList.length - 1].id));
      setPermissions(pRes.data || []);
      setCities(cRes.data || []);
    } catch (err) {
      addToast(extractApiError(err), 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const createUser = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiClient.post('/auth/users/', {
        username,
        email,
        full_name: fullName,
        password,
        role_id: Number(roleId),
        assigned_zone: zone,
        is_active: true,
      });
      addToast(`Created account '${username}'.`, 'success');
      setUsername('');
      setEmail('');
      setFullName('');
      setPassword('');
      loadAll();
    } catch (err) {
      addToast(extractApiError(err), 'error');
    }
  };

  const toggleActive = async (u: any) => {
    try {
      await apiClient.patch(`/auth/users/${u.id}/`, { is_active: !u.is_active });
      addToast(`${u.username} ${!u.is_active ? 'activated' : 'deactivated'}.`, 'info');
      loadAll();
    } catch (err) {
      addToast(extractApiError(err), 'error');
    }
  };

  const changeUserRole = async (u: any, newRoleId: string) => {
    try {
      await apiClient.patch(`/auth/users/${u.id}/`, { role_id: Number(newRoleId) });
      addToast(`Updated role for ${u.username}.`, 'success');
      loadAll();
    } catch (err) {
      addToast(extractApiError(err), 'error');
    }
  };

  const deleteUser = async (u: any) => {
    try {
      await apiClient.delete(`/auth/users/${u.id}/`);
      addToast(`Deleted user ${u.username}.`, 'info');
      loadAll();
    } catch (err) {
      addToast(extractApiError(err), 'error');
    }
  };

  const addCity = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiClient.post('/geo/cities/', {
        name: cityName,
        state: cityState,
        country: 'India',
        center_lat: Number(cityLat),
        center_lng: Number(cityLng),
        default_zoom: 12,
        is_active: true,
      });
      addToast(`Added city configuration: ${cityName}`, 'success');
      setCityName('');
      loadAll();
    } catch (err) {
      addToast(extractApiError(err), 'error');
    }
  };

  if (loading && users.length === 0) return <LoadingState label="Loading RBAC & city registry..." />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-gray-900">Super Admin: Users, RBAC & City Configuration</h1>
        <p className="text-xs text-gray-500 mt-0.5">
          Manage platform accounts, assign roles, inspect permission matrices, and configure multi-city expansion across Andhra Pradesh and India.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <form onSubmit={createUser} className="saas-card p-5 space-y-3">
          <h2 className="text-sm font-bold text-gray-900 flex items-center gap-2">
            <UserPlus className="w-4 h-4 text-teal-700" /> Create User Account
          </h2>
          <input
            required
            className="saas-input text-xs"
            placeholder="Full Name"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
          />
          <div className="grid grid-cols-2 gap-2">
            <input
              required
              className="saas-input text-xs"
              placeholder="Username"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
            />
            <input
              required
              type="email"
              className="saas-input text-xs"
              placeholder="Email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </div>
          <div className="grid grid-cols-2 gap-2">
            <select
              className="saas-input text-xs"
              value={roleId}
              onChange={(e) => setRoleId(e.target.value)}
            >
              {roles.map((r) => (
                <option key={r.id} value={r.id}>{r.name}</option>
              ))}
            </select>
            <input
              className="saas-input text-xs"
              placeholder="Assigned Zone"
              value={zone}
              onChange={(e) => setZone(e.target.value)}
            />
          </div>
          <input
            required
            type="password"
            minLength={8}
            className="saas-input text-xs"
            placeholder="Initial Password (min 8 chars)"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
          <button type="submit" className="btn-primary w-full text-xs">
            Create & Assign Role
          </button>
        </form>

        <div className="saas-card p-5 lg:col-span-2">
          <h2 className="text-sm font-bold text-gray-900 flex items-center gap-2 mb-3">
            <Users className="w-4 h-4 text-teal-700" /> Platform User Accounts ({users.length})
          </h2>
          <div className="overflow-x-auto max-h-80 overflow-y-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-gray-200 text-gray-500 uppercase">
                  <th className="py-2 pr-3">User</th>
                  <th className="py-2 pr-3">Role Assignment</th>
                  <th className="py-2 pr-3">Zone</th>
                  <th className="py-2 pr-3">Status</th>
                  <th className="py-2 pr-3">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {users.map((u) => (
                  <tr key={u.id}>
                    <td className="py-2 pr-3">
                      <p className="font-semibold text-gray-900">{u.full_name}</p>
                      <p className="font-mono text-[11px] text-gray-500">{u.username} · {u.email}</p>
                    </td>
                    <td className="py-2 pr-3">
                      <select
                        className="saas-input py-1 text-xs"
                        value={u.role || ''}
                        onChange={(e) => changeUserRole(u, e.target.value)}
                      >
                        {roles.map((r) => (
                          <option key={r.id} value={r.id}>{r.name}</option>
                        ))}
                      </select>
                    </td>
                    <td className="py-2 pr-3 text-gray-600">{u.assigned_zone}</td>
                    <td className="py-2 pr-3">
                      <StatusBadge label={u.is_active ? 'active' : 'inactive'} />
                    </td>
                    <td className="py-2 pr-3 flex items-center gap-1.5">
                      <button
                        onClick={() => toggleActive(u)}
                        className="btn-secondary text-[11px] py-1 px-2"
                      >
                        {u.is_active ? 'Deactivate' : 'Activate'}
                      </button>
                      <button
                        onClick={() => deleteUser(u)}
                        className="p-1.5 rounded border border-red-200 text-red-600 hover:bg-red-50"
                        title="Delete user"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Roles & Permissions Matrix */}
      <div className="saas-card p-5">
        <h2 className="text-sm font-bold text-gray-900 flex items-center gap-2 mb-3">
          <Shield className="w-4 h-4 text-teal-700" /> RBAC Role Definitions ({roles.length} Roles · {permissions.length} Permissions)
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {roles.map((r) => (
            <div key={r.id} className="p-4 rounded-xl border border-gray-200 bg-[#F7F7F5] space-y-2">
              <div className="flex items-center justify-between">
                <p className="text-sm font-bold text-gray-900">{r.name}</p>
                <span className="text-[11px] font-mono text-teal-800">{r.user_count} users</span>
              </div>
              <p className="text-xs text-gray-600">{r.description}</p>
              <div className="flex flex-wrap gap-1 pt-1">
                {(r.permissions || []).slice(0, 8).map((p: string) => (
                  <span key={p} className="px-1.5 py-0.5 rounded bg-white border border-gray-200 font-mono text-[10px] text-gray-700">
                    {p}
                  </span>
                ))}
                {(r.permissions || []).length > 8 && (
                  <span className="text-[10px] text-teal-700 font-semibold">
                    +{r.permissions.length - 8} more
                  </span>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* City Configurations */}
      <div className="saas-card p-5 grid grid-cols-1 lg:grid-cols-3 gap-6">
        <form onSubmit={addCity} className="space-y-3">
          <h2 className="text-sm font-bold text-gray-900 flex items-center gap-2">
            <MapPin className="w-4 h-4 text-teal-700" /> Add Expansion City
          </h2>
          <input
            required
            className="saas-input text-xs"
            placeholder="City Name (e.g., Kakinada)"
            value={cityName}
            onChange={(e) => setCityName(e.target.value)}
          />
          <input
            required
            className="saas-input text-xs"
            placeholder="State"
            value={cityState}
            onChange={(e) => setCityState(e.target.value)}
          />
          <div className="grid grid-cols-2 gap-2">
            <input
              required
              className="saas-input text-xs"
              placeholder="Center Lat"
              value={cityLat}
              onChange={(e) => setCityLat(e.target.value)}
            />
            <input
              required
              className="saas-input text-xs"
              placeholder="Center Lng"
              value={cityLng}
              onChange={(e) => setCityLng(e.target.value)}
            />
          </div>
          <button type="submit" className="btn-primary w-full text-xs">
            Configure City
          </button>
        </form>

        <div className="lg:col-span-2 overflow-x-auto">
          <h2 className="text-sm font-bold text-gray-900 mb-3">Configured Cities ({cities.length})</h2>
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="border-b border-gray-200 text-gray-500 uppercase">
                <th className="py-2 pr-4">City</th>
                <th className="py-2 pr-4">State</th>
                <th className="py-2 pr-4">Coordinates</th>
                <th className="py-2 pr-4">Segments / Nodes</th>
                <th className="py-2 pr-4">Role</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {cities.map((c) => (
                <tr key={c.id}>
                  <td className="py-2 pr-4 font-semibold text-gray-900">{c.name}</td>
                  <td className="py-2 pr-4 text-gray-600">{c.state}</td>
                  <td className="py-2 pr-4 font-mono">{c.center_lat}, {c.center_lng}</td>
                  <td className="py-2 pr-4">{c.segment_count} / {c.location_count}</td>
                  <td className="py-2 pr-4">
                    <StatusBadge label={c.is_primary ? 'active' : 'submitted'} />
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
