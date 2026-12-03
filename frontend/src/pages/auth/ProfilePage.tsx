import React, { useState, useEffect } from 'react';
import { UserCircle2, Bell, CheckCheck, Shield } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import { apiClient, extractApiError } from '../../api/client';

export const ProfilePage: React.FC = () => {
  const { user, refreshProfile } = useAuth();
  const { addToast } = useToast();
  const [fullName, setFullName] = useState(user?.full_name || '');
  const [phone, setPhone] = useState(user?.phone || '');
  const [department, setDepartment] = useState(user?.department || '');
  const [notifications, setNotifications] = useState<any[]>([]);

  const loadNotifications = async () => {
    try {
      const res = await apiClient.get('/auth/notifications/');
      setNotifications(res.data.results || res.data || []);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    loadNotifications();
  }, []);

  const saveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiClient.patch('/auth/me/', { full_name: fullName, phone, department });
      await refreshProfile();
      addToast('Profile updated successfully.', 'success');
    } catch (err) {
      addToast(extractApiError(err), 'error');
    }
  };

  const markRead = async () => {
    await apiClient.post('/auth/notifications/mark_all_read/');
    loadNotifications();
    addToast('All notifications marked read.', 'info');
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-gray-900">User Profile & Permissions</h1>
        <p className="text-xs text-gray-500 mt-0.5">
          Manage your profile details, inspect assigned RBAC permissions, and view notifications.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <form onSubmit={saveProfile} className="saas-card p-5 space-y-4">
          <div className="flex items-center gap-3 pb-3 border-b border-gray-200">
            <UserCircle2 className="w-10 h-10 text-teal-700" />
            <div>
              <p className="text-sm font-bold text-gray-900">{user?.username}</p>
              <p className="text-xs text-teal-700 font-medium">{user?.role_name}</p>
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-gray-700 mb-1">Full Name</label>
            <input className="saas-input" value={fullName} onChange={(e) => setFullName(e.target.value)} />
          </div>
          <div>
            <label className="block text-xs font-semibold text-gray-700 mb-1">Phone</label>
            <input className="saas-input" value={phone} onChange={(e) => setPhone(e.target.value)} />
          </div>
          <div>
            <label className="block text-xs font-semibold text-gray-700 mb-1">Department</label>
            <input className="saas-input" value={department} onChange={(e) => setDepartment(e.target.value)} />
          </div>
          <button type="submit" className="btn-primary w-full">
            Save Profile
          </button>
        </form>

        <div className="saas-card p-5">
          <h2 className="text-sm font-bold text-gray-900 flex items-center gap-2 mb-3">
            <Shield className="w-4 h-4 text-teal-700" />
            Granted RBAC Permissions ({user?.permissions?.length || 0})
          </h2>
          <div className="flex flex-wrap gap-1.5 max-h-72 overflow-y-auto">
            {user?.permissions?.map((p) => (
              <span
                key={p}
                className="px-2 py-1 rounded bg-gray-100 text-gray-700 font-mono text-[11px]"
              >
                {p}
              </span>
            ))}
          </div>
        </div>

        <div className="saas-card p-5">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-bold text-gray-900 flex items-center gap-2">
              <Bell className="w-4 h-4 text-amber-600" />
              Notifications
            </h2>
            <button onClick={markRead} className="text-xs text-teal-700 font-medium flex items-center gap-1">
              <CheckCheck className="w-3.5 h-3.5" /> Mark read
            </button>
          </div>
          <div className="space-y-2.5 max-h-72 overflow-y-auto">
            {notifications.length === 0 ? (
              <p className="text-xs text-gray-500">No notifications yet.</p>
            ) : (
              notifications.map((n) => (
                <div
                  key={n.id}
                  className={`p-3 rounded-lg border text-xs ${
                    n.is_read ? 'bg-white border-gray-200' : 'bg-teal-50/50 border-teal-200'
                  }`}
                >
                  <p className="font-semibold text-gray-900">{n.title}</p>
                  <p className="text-gray-600 mt-0.5">{n.message}</p>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
