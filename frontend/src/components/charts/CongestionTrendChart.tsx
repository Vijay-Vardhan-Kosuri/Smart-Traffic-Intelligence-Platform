import React from 'react';
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip } from 'recharts';

export const CongestionTrendChart: React.FC<{ data: Record<string, unknown>[] }> = ({ data }) => (
  <div className="h-64">
    <ResponsiveContainer width="100%" height="100%">
      <AreaChart data={data}>
        <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
        <XAxis dataKey="date" tick={{ fontSize: 11 }} />
        <YAxis tick={{ fontSize: 11 }} unit="%" />
        <Tooltip />
        <Area type="monotone" dataKey="avg_congestion" name="Avg Congestion %" stroke="#0F766E" fill="#CCFBF1" strokeWidth={2} />
      </AreaChart>
    </ResponsiveContainer>
  </div>
);
