import React from 'react';
import { ROLE_LABELS } from '../../constants/rbacNavigation';
import type { RoleSlug } from '../../types';

export const RoleBadge: React.FC<{ role: RoleSlug }> = ({ role }) => (
  <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-teal-50 text-teal-800 border border-teal-200">
    {ROLE_LABELS[role] || role}
  </span>
);
