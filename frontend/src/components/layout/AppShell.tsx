import React, { useState } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  Activity,
  Search,
  Gauge,
  ShieldAlert,
  MapPin,
  TrendingUp,
  Route,
  Map as MapIcon,
  Database,
  Cpu,
  BellRing,
  FileBarChart2,
  Users,
  ClipboardList,
  LogOut,
  Menu,
  X,
  UserCircle2,
  Compass,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import type { RoleSlug } from '../../types';

interface NavItem {
  to: string;
  label: string;
  icon: React.ReactNode;
  roles?: RoleSlug[];
  perm?: string;
}

const NAV_ITEMS: NavItem[] = [
  { to: '/dashboard', label: 'Intelligence Overview', icon: <Activity className="w-4 h-4" /> },
  { to: '/search', label: 'Traffic Search', icon: <Search className="w-4 h-4" /> },
  { to: '/congestion-predict', label: 'Congestion Prediction', icon: <Gauge className="w-4 h-4" />, perm: 'traffic.predict' },
  { to: '/accident-risk', label: 'Accident Risk', icon: <ShieldAlert className="w-4 h-4" />, perm: 'accidents.predict' },
  { to: '/hotspots', label: 'Accident Hotspots', icon: <MapPin className="w-4 h-4" /> },
  { to: '/forecasting', label: 'Peak Forecasting', icon: <TrendingUp className="w-4 h-4" /> },
  { to: '/routes', label: 'Route Advisor', icon: <Route className="w-4 h-4" /> },
  { to: '/map', label: 'Geospatial Map', icon: <MapIcon className="w-4 h-4" /> },
  { to: '/alerts', label: 'Alerts & Incidents', icon: <BellRing className="w-4 h-4" /> },
  { to: '/datasets', label: 'Dataset Studio', icon: <Database className="w-4 h-4" />, perm: 'datasets.view' },
  { to: '/ml-models', label: 'ML Model Lab', icon: <Cpu className="w-4 h-4" />, perm: 'ml.view' },
  { to: '/reports', label: 'Reports Export', icon: <FileBarChart2 className="w-4 h-4" />, perm: 'reports.generate' },
  { to: '/admin/users', label: 'Users, Roles & Cities', icon: <Users className="w-4 h-4" />, roles: ['super_admin'] },
  { to: '/admin/audit', label: 'Audit & Health', icon: <ClipboardList className="w-4 h-4" />, roles: ['super_admin'] },
];

export const AppShell: React.FC = () => {
  const { user, logout, hasRole, hasPermission } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const visibleNav = NAV_ITEMS.filter((item) => {
    if (item.roles && !hasRole(...item.roles)) return false;
    if (item.perm && !hasPermission(item.perm)) return false;
    return true;
  });

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  return (
    <div className="min-h-screen flex bg-[#F7F7F5] text-gray-900">
      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 bg-white border-r border-gray-200 flex flex-col transition-transform duration-200 lg:translate-x-0 lg:static ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="h-16 px-4 border-b border-gray-200 flex items-center justify-between">
          <button
            onClick={() => navigate('/dashboard')}
            className="flex items-center gap-2.5 text-left"
          >
            <div className="w-8 h-8 rounded-lg bg-teal-700 text-white flex items-center justify-center shrink-0">
              <Compass className="w-4 h-4" />
            </div>
            <div>
              <p className="text-sm font-bold tracking-tight text-gray-900 leading-none">
                Vijayawada TrafficIQ
              </p>
              <p className="text-[11px] text-gray-500 mt-0.5">Mobility & Safety Intel</p>
            </div>
          </button>
          <button
            onClick={() => setSidebarOpen(false)}
            className="lg:hidden p-1 text-gray-500 hover:text-gray-800"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto p-3 space-y-1">
          {visibleNav.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-teal-50 text-teal-800 border border-teal-100'
                    : 'text-gray-600 hover:bg-gray-100 hover:text-gray-900'
                }`
              }
            >
              {item.icon}
              <span>{item.label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="p-3 border-t border-gray-200 space-y-2">
          <button
            onClick={() => {
              setSidebarOpen(false);
              navigate('/profile');
            }}
            className="w-full flex items-center gap-2.5 px-2.5 py-2 rounded-lg hover:bg-gray-100 text-left"
          >
            <UserCircle2 className="w-8 h-8 text-teal-700 shrink-0" />
            <div className="min-w-0 flex-1">
              <p className="text-xs font-semibold text-gray-900 truncate">
                {user?.full_name || user?.username}
              </p>
              <p className="text-[11px] text-teal-700 font-medium truncate">
                {user?.role_name}
              </p>
            </div>
          </button>
          <button
            onClick={handleLogout}
            className="w-full flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-medium text-gray-600 hover:bg-red-50 hover:text-red-700 transition-colors"
          >
            <LogOut className="w-3.5 h-3.5" />
            <span>Sign out</span>
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-16 bg-white border-b border-gray-200 px-4 lg:px-6 flex items-center justify-between gap-4 sticky top-0 z-30">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden p-2 rounded-lg border border-gray-200 text-gray-600"
            >
              <Menu className="w-4 h-4" />
            </button>
            <div className="hidden sm:flex items-center gap-2 text-xs text-gray-500">
              <span className="inline-block w-2 h-2 rounded-full bg-teal-600" />
              <span className="font-medium text-gray-700">Vijayawada, Andhra Pradesh</span>
              <span>·</span>
              <span>OSM Corridor Network Active</span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={() => navigate('/search')}
              className="hidden md:inline-flex items-center gap-2 px-3 py-1.5 rounded-lg border border-gray-200 bg-gray-50 hover:bg-gray-100 text-xs text-gray-600"
            >
              <Search className="w-3.5 h-3.5 text-teal-700" />
              <span>Quick Corridor Search...</span>
            </button>
            <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-teal-50 text-teal-800 border border-teal-200">
              {user?.role_name}
            </span>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-6 max-w-[1440px] w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
