import React from 'react';
import { Filter } from 'lucide-react';

export const FilterBar: React.FC<{
  children: React.ReactNode;
  onReset?: () => void;
}> = ({ children, onReset }) => (
  <div className="saas-card p-4 flex flex-wrap items-end gap-3">
    <div className="flex items-center gap-1.5 text-xs font-semibold text-gray-700 mr-2 self-center">
      <Filter className="w-3.5 h-3.5 text-teal-700" /> Filters:
    </div>
    {children}
    {onReset && (
      <button type="button" onClick={onReset} className="btn-secondary text-xs py-1.5">
        Reset
      </button>
    )}
  </div>
);
