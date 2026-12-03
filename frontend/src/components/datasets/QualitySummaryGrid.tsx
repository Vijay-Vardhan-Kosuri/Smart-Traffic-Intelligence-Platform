import React from 'react';
import { MetricPill } from '../common/MetricPill';

export const QualitySummaryGrid: React.FC<{
  rows: number;
  columns: number;
  missing: number;
  duplicates: number;
}> = ({ rows, columns, missing, duplicates }) => (
  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
    <MetricPill label="Rows" value={rows} />
    <MetricPill label="Columns" value={columns} />
    <MetricPill label="Missing Cells" value={missing} />
    <MetricPill label="Duplicate Rows" value={duplicates} />
  </div>
);
