import React, { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import {
  Search,
  Compass,
  Gauge,
  ShieldAlert,
  Route,
  MapPin,
  TrendingUp,
  ArrowRight,
  Lock,
  Layers,
  Cpu,
  Clock,
} from 'lucide-react';
import { apiClient } from '../api/client';
import { DataSourceBadge, StatusBadge } from '../components/common/UIPrimitives';
import { useAuth } from '../context/AuthContext';

const POPULAR_LOCATIONS = [
  'Benz Circle',
  'MG Road',
  'Eluru Road',
  'Bandar Road',
  'Kanuru',
  'Ramavarappadu Ring',
  'Auto Nagar',
  'Bhavanipuram',
  'Vijayawada Railway Station',
];

export const LandingPage: React.FC = () => {
  const navigate = useNavigate();
  const { isAuthenticated } = useAuth();
  const [query, setQuery] = useState('Benz Circle');
  const [preview, setPreview] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const runPreviewSearch = async (q: string) => {
    setQuery(q);
    setLoading(true);
    try {
      const res = await apiClient.get('/traffic/search/', { params: { q } });
      setPreview(res.data);
    } catch {
      setPreview(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    runPreviewSearch('Benz Circle');
  }, []);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;
    runPreviewSearch(query.trim());
  };

  return (
    <div className="min-h-screen bg-[#F7F7F5] text-gray-900">
      {/* Top SaaS Navigation */}
      <header className="bg-white border-b border-gray-200 sticky top-0 z-30">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-teal-700 text-white flex items-center justify-center">
              <Compass className="w-4 h-4" />
            </div>
            <div>
              <span className="font-bold text-base tracking-tight text-gray-900">
                Vijayawada TrafficIQ
              </span>
              <span className="hidden sm:inline-block ml-2 text-[11px] font-medium px-2 py-0.5 rounded bg-teal-50 text-teal-800 border border-teal-200">
                Andhra Pradesh Corridor Intelligence
              </span>
            </div>
          </Link>

          <nav className="hidden md:flex items-center gap-6 text-sm font-medium text-gray-600">
            <a href="#checker" className="hover:text-teal-700">
              Traffic Checker
            </a>
            <a href="#capabilities" className="hover:text-teal-700">
              ML & Geospatial
            </a>
            <a href="#roles" className="hover:text-teal-700">
              RBAC Architecture
            </a>
          </nav>

          <div className="flex items-center gap-2.5">
            {isAuthenticated ? (
              <button onClick={() => navigate('/dashboard')} className="btn-primary">
                Open Dashboard <ArrowRight className="w-4 h-4" />
              </button>
            ) : (
              <>
                <Link to="/login" className="btn-secondary">
                  Sign in
                </Link>
                <Link to="/register" className="btn-primary">
                  Citizen Sign up
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Ahrefs Traffic Checker-Inspired Hero */}
      <section id="checker" className="pt-12 pb-10 px-4 sm:px-6 border-b border-gray-200 bg-white">
        <div className="max-w-5xl mx-auto text-center">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-teal-50 border border-teal-200 text-teal-800 text-xs font-semibold mb-4">
            <MapPin className="w-3.5 h-3.5" />
            Smart Traffic & Accident Intelligence Platform · Vijayawada
          </div>
          <h1 className="text-3xl sm:text-5xl font-extrabold tracking-tight text-gray-900 leading-tight">
            Inspect any Vijayawada road, junction, or corridor
          </h1>
          <p className="mt-3 text-base sm:text-lg text-gray-600 max-w-2xl mx-auto">
            Analyze historical congestion patterns, ML-predicted bottlenecks, DBSCAN accident
            hotspots, peak hours, and safer alternative routes across Vijayawada's road network.
          </p>

          {/* Prominent Search Bar */}
          <form
            onSubmit={handleSubmit}
            className="mt-7 max-w-3xl mx-auto bg-white border-2 border-gray-200 focus-within:border-teal-600 rounded-xl p-1.5 shadow-sm flex flex-col sm:flex-row gap-2"
          >
            <div className="flex-1 flex items-center gap-2.5 px-3">
              <Search className="w-5 h-5 text-gray-400 shrink-0" />
              <input
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Enter junction, road, locality, or lat,lng (e.g., Benz Circle, MG Road, 16.497,80.656)"
                className="w-full py-2.5 text-sm sm:text-base text-gray-900 placeholder-gray-400 focus:outline-none"
              />
            </div>
            <button type="submit" disabled={loading} className="btn-primary px-6 py-3 text-sm">
              {loading ? 'Analyzing...' : 'Check Traffic'}
            </button>
          </form>

          {/* Quick Location Pills */}
          <div className="mt-4 flex flex-wrap items-center justify-center gap-2">
            <span className="text-xs font-medium text-gray-500">Popular corridors:</span>
            {POPULAR_LOCATIONS.map((loc) => (
              <button
                key={loc}
                type="button"
                onClick={() => runPreviewSearch(loc)}
                className={`px-2.5 py-1 rounded-md text-xs font-medium border transition-colors ${
                  query.toLowerCase() === loc.toLowerCase()
                    ? 'bg-teal-700 text-white border-teal-700'
                    : 'bg-gray-50 text-gray-700 border-gray-200 hover:border-teal-500'
                }`}
              >
                {loc}
              </button>
            ))}
          </div>
        </div>
      </section>

      {/* Live Analytical Snapshot Card */}
      <section className="py-10 px-4 sm:px-6 max-w-6xl mx-auto">
        {preview?.found && (
          <div className="saas-card p-6">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 pb-4 border-b border-gray-200">
              <div>
                <div className="flex items-center gap-2 flex-wrap">
                  <h2 className="text-lg font-bold text-gray-900">
                    {preview.road_segment?.name}
                  </h2>
                  <span className="text-xs font-mono px-2 py-0.5 rounded bg-gray-100 text-gray-700">
                    {preview.road_segment?.code}
                  </span>
                  <DataSourceBadge sourceType={preview.current_traffic?.data_source_type} />
                </div>
                <p className="text-xs text-gray-500 mt-1">
                  {preview.matched_location?.name} · {preview.road_segment?.road_type} ·{' '}
                  {preview.road_segment?.lanes} lanes · {preview.road_segment?.length_km} km
                </p>
              </div>
              <button
                onClick={() => navigate(isAuthenticated ? `/search?q=${encodeURIComponent(query)}` : '/login')}
                className="btn-secondary text-xs"
              >
                Open Full Intelligence Report <ArrowRight className="w-3.5 h-3.5" />
              </button>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mt-5">
              <div className="p-4 rounded-xl bg-[#F7F7F5] border border-gray-200">
                <p className="text-xs font-medium text-gray-500">Latest Observed Congestion</p>
                <div className="flex items-center justify-between mt-1.5">
                  <span className="text-2xl font-bold text-gray-900">
                    {preview.current_traffic?.congestion_pct ?? '--'}%
                  </span>
                  <StatusBadge label={preview.current_traffic?.congestion_level || 'Unavailable'} />
                </div>
                <p className="text-[11px] text-gray-500 mt-1.5">
                  Avg speed: {preview.current_traffic?.avg_speed_kmph ?? '--'} km/h
                </p>
              </div>

              <div className="p-4 rounded-xl bg-[#F7F7F5] border border-gray-200">
                <div className="flex items-center justify-between">
                  <p className="text-xs font-medium text-gray-500">ML Predicted Congestion</p>
                  <DataSourceBadge isPrediction />
                </div>
                <div className="flex items-center justify-between mt-1.5">
                  <span className="text-2xl font-bold text-teal-800">
                    {preview.congestion_prediction?.model_available
                      ? `${preview.congestion_prediction.congestion_pct}%`
                      : 'No Model'}
                  </span>
                  {preview.congestion_prediction?.model_available && (
                    <StatusBadge label={preview.congestion_prediction.congestion_category} />
                  )}
                </div>
                <p className="text-[11px] text-gray-500 mt-1.5">
                  {preview.congestion_prediction?.model_available
                    ? `${preview.congestion_prediction.model_name} (${preview.congestion_prediction.model_version})`
                    : preview.congestion_prediction?.message}
                </p>
              </div>

              <div className="p-4 rounded-xl bg-[#F7F7F5] border border-gray-200">
                <p className="text-xs font-medium text-gray-500">ML Accident Risk Score</p>
                <div className="flex items-center justify-between mt-1.5">
                  <span className="text-2xl font-bold text-gray-900">
                    {preview.accident_risk_prediction?.model_available
                      ? `${preview.accident_risk_prediction.risk_score}/100`
                      : '--'}
                  </span>
                  {preview.accident_risk_prediction?.model_available && (
                    <StatusBadge label={preview.accident_risk_prediction.risk_category} />
                  )}
                </div>
                <p className="text-[11px] text-gray-500 mt-1.5">
                  Confirmed records on corridor: {preview.accident_history?.total_accidents ?? 0}
                </p>
              </div>

              <div className="p-4 rounded-xl bg-[#F7F7F5] border border-gray-200">
                <p className="text-xs font-medium text-gray-500">Peak Traffic Window</p>
                <div className="flex items-center gap-1.5 mt-1.5">
                  <Clock className="w-5 h-5 text-amber-600" />
                  <span className="text-xl font-bold text-gray-900">
                    {preview.peak_hours?.[0]?.hour || '18:00'}
                  </span>
                </div>
                <p className="text-[11px] text-gray-500 mt-1.5">
                  Peak avg congestion: {preview.peak_hours?.[0]?.avg_congestion ?? '--'}%
                </p>
              </div>
            </div>
          </div>
        )}

        {/* Core Capabilities Grid */}
        <div id="capabilities" className="mt-12">
          <div className="text-center max-w-2xl mx-auto mb-8">
            <h2 className="text-2xl font-bold text-gray-900">
              End-to-End Mobility & Road Safety Intelligence
            </h2>
            <p className="text-sm text-gray-600 mt-1.5">
              Built with Django REST Framework, Scikit-learn, XGBoost, Statsmodels, GeoPandas, and
              OpenStreetMap routing.
            </p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
            {[
              {
                icon: <Gauge className="w-5 h-5 text-teal-700" />,
                title: 'Congestion Prediction',
                desc: 'Chronologically validated Random Forest & XGBoost regressors predicting expected volume, speed, and congestion category.',
              },
              {
                icon: <ShieldAlert className="w-5 h-5 text-red-600" />,
                title: 'Accident Risk & Hotspots',
                desc: 'DBSCAN & K-Means geospatial clustering via GeoPandas/Shapely paired with Logistic Regression, RF, and XGBoost risk scoring.',
              },
              {
                icon: <TrendingUp className="w-5 h-5 text-amber-600" />,
                title: 'Peak Traffic Forecasting',
                desc: 'Hourly, daily, and weekly time-series forecasting with 95% confidence intervals and weekday vs. weekend profiles.',
              },
              {
                icon: <Route className="w-5 h-5 text-teal-700" />,
                title: 'Alternative Route Advisor',
                desc: 'Multi-criteria OpenStreetMap graph routing minimizing estimated travel time, predicted congestion, and accident exposure.',
              },
              {
                icon: <Layers className="w-5 h-5 text-gray-700" />,
                title: 'Dataset Quality Studio',
                desc: 'CSV/Excel ingestion, missing-value & duplicate diagnostics, automated cleaning, feature selection, and dataset versioning.',
              },
              {
                icon: <Cpu className="w-5 h-5 text-teal-700" />,
                title: 'ML Governance & Approval',
                desc: 'Data Scientists train and submit models; only Super Admins approve and activate models for production predictions.',
              },
            ].map((item) => (
              <div key={item.title} className="saas-card p-5">
                <div className="w-9 h-9 rounded-lg bg-gray-100 flex items-center justify-center mb-3">
                  {item.icon}
                </div>
                <h3 className="text-sm font-bold text-gray-900">{item.title}</h3>
                <p className="text-xs text-gray-600 mt-1.5 leading-relaxed">{item.desc}</p>
              </div>
            ))}
          </div>
        </div>

        {/* RBAC Architecture Summary */}
        <div id="roles" className="mt-12 saas-card p-6">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-5">
            <div>
              <h2 className="text-lg font-bold text-gray-900 flex items-center gap-2">
                <Lock className="w-4 h-4 text-teal-700" />
                6-Tier Role-Based Access Control (RBAC)
              </h2>
              <p className="text-xs text-gray-500 mt-0.5">
                Enforced at API endpoint, dataset, and action levels with complete audit logging.
              </p>
            </div>
            <Link to="/login" className="btn-primary text-xs">
              Explore Role Dashboards
            </Link>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 text-xs">
            {[
              ['Super Admin', 'Unrestricted platform governance, RBAC, city boundaries, ML approval & audit logs.'],
              ['Traffic Control Administrator', 'City-wide congestion monitoring, peak hours, alerts, route advisories & traffic reports.'],
              ['Traffic Operations Officer', 'Field incident tracking, status updates, operational notes & zone alert monitoring.'],
              ['Road Safety & Accident Analyst', 'Accident frequency/severity analytics, DBSCAN hotspots, risk scoring & safety reports.'],
              ['Data Scientist / ML Engineer', 'Dataset cleaning, feature engineering, model training/comparison & submission for approval.'],
              ['Public User / Citizen', 'Corridor search, public congestion & hotspot visibility, route guidance & incident reporting.'],
            ].map(([role, desc]) => (
              <div key={role} className="p-3.5 rounded-lg border border-gray-200 bg-[#F7F7F5]">
                <p className="font-semibold text-gray-900">{role}</p>
                <p className="text-gray-600 mt-1 leading-relaxed">{desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
};
