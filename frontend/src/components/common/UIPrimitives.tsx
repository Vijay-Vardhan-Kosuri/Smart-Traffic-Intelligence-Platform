import React from 'react';
import { Loader2, Inbox, ShieldAlert, Database, Cpu } from 'lucide-react';

export const StatCard: React.FC<{
  title: string;
  value: string | number;
  subtitle?: string;
  icon: React.ReactNode;
  accent?: 'teal' | 'amber' | 'red' | 'slate';
}> = ({ title, value, subtitle, icon, accent = 'teal' }) => {
  const accentStyles = {
    teal: 'bg-teal-50 text-teal-700 border-teal-100',
    amber: 'bg-amber-50 text-amber-700 border-amber-100',
    red: 'bg-red-50 text-red-700 border-red-100',
    slate: 'bg-gray-100 text-gray-700 border-gray-200',
  };

  return (
    <div className="saas-card p-4 flex items-start justify-between gap-3">
      <div>
        <p className="text-xs font-medium uppercase tracking-wide text-gray-500">{title}</p>
        <p className="text-2xl font-bold text-gray-900 mt-1 tabular-nums">{value}</p>
        {subtitle && <p className="text-xs text-gray-500 mt-1">{subtitle}</p>}
      </div>
      <div className={`p-2.5 rounded-lg border ${accentStyles[accent]}`}>{icon}</div>
    </div>
  );
};

export const StatusBadge: React.FC<{ label: string }> = ({ label }) => {
  const norm = (label || '').toLowerCase();
  let cls = 'bg-gray-100 text-gray-700 border-gray-200';
  if (['low', 'good', 'resolved', 'approved', 'healthy', 'active', 'validated', 'cleaned'].includes(norm)) {
    cls = 'bg-emerald-50 text-emerald-700 border-emerald-200';
  } else if (['moderate', 'medium', 'in_progress', 'acknowledged', 'submitted'].includes(norm)) {
    cls = 'bg-amber-50 text-amber-700 border-amber-200';
  } else if (['high', 'warning', 'reported', 'draft'].includes(norm)) {
    cls = 'bg-orange-50 text-orange-700 border-orange-200';
  } else if (['severe', 'critical', 'fatal', 'failed', 'rejected', 'inactive'].includes(norm)) {
    cls = 'bg-red-50 text-red-700 border-red-200';
  }

  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded-md text-xs font-semibold border ${cls}`}>
      {label.replace(/_/g, ' ')}
    </span>
  );
};

export const DataSourceBadge: React.FC<{ sourceType?: string; isPrediction?: boolean }> = ({
  sourceType,
  isPrediction,
}) => {
  if (isPrediction || sourceType === 'MODEL_PREDICTED') {
    return (
      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-xs font-medium bg-teal-50 text-teal-800 border border-teal-200">
        <Cpu className="w-3 h-3" /> Model Prediction
      </span>
    );
  }
  if (sourceType === 'REAL_VERIFIED') {
    return (
      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-xs font-medium bg-emerald-50 text-emerald-800 border border-emerald-200">
        <Database className="w-3 h-3" /> Verified Data
      </span>
    );
  }
  if (sourceType === 'PUBLIC_HISTORICAL') {
    return (
      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-xs font-medium bg-gray-100 text-gray-700 border border-gray-200">
        <Database className="w-3 h-3" /> Public / OSM Source
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-xs font-medium bg-amber-50 text-amber-800 border border-amber-200">
      <ShieldAlert className="w-3 h-3" /> Calibrated Demo Data
    </span>
  );
};

export const LoadingState: React.FC<{ label?: string }> = ({ label = 'Loading intelligence data...' }) => (
  <div className="saas-card p-10 flex flex-col items-center justify-center text-gray-500 gap-2">
    <Loader2 className="w-6 h-6 animate-spin text-teal-600" />
    <p className="text-sm font-medium">{label}</p>
  </div>
);

export const EmptyState: React.FC<{ title: string; description: string }> = ({
  title,
  description,
}) => (
  <div className="saas-card p-10 flex flex-col items-center justify-center text-center">
    <div className="p-3 rounded-full bg-gray-100 text-gray-500 mb-3">
      <Inbox className="w-5 h-5" />
    </div>
    <h3 className="text-sm font-semibold text-gray-900">{title}</h3>
    <p className="text-xs text-gray-500 mt-1 max-w-md">{description}</p>
  </div>
);
