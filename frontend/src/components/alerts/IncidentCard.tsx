import React from 'react';
import { StatusBadge } from '../common/UIPrimitives';

export const IncidentCard: React.FC<{
  id: number;
  title: string;
  description: string;
  priority: string;
  status: string;
}> = ({ id, title, description, priority, status }) => (
  <div className="p-4 rounded-xl border border-gray-200 bg-[#F7F7F5] space-y-1.5">
    <div className="flex items-center justify-between gap-2">
      <span className="text-xs font-bold text-gray-900">#{id} · {title}</span>
      <div className="flex gap-1.5">
        <StatusBadge label={priority} />
        <StatusBadge label={status} />
      </div>
    </div>
    <p className="text-xs text-gray-600">{description}</p>
  </div>
);
