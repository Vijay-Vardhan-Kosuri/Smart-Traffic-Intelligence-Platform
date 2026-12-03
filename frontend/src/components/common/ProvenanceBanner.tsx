import React from 'react';
import { AlertTriangle } from 'lucide-react';

export const ProvenanceBanner: React.FC<{ message: string }> = ({ message }) => (
  <div className="p-3.5 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900 flex items-center gap-2">
    <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0" />
    <span>{message}</span>
  </div>
);
