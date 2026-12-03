import React from 'react';
import { ResponsiveContainer, ComposedChart, Area, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend } from 'recharts';

export const ForecastConfidenceChart: React.FC<{ data: Record<string, unknown>[] }> = ({ data }) => (
  <div className="h-72">
    <ResponsiveContainer width="100%" height="100%">
      <ComposedChart data={data}>
        <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
        <XAxis dataKey="label" tick={{ fontSize: 11 }} />
        <YAxis tick={{ fontSize: 11 }} />
        <Tooltip />
        <Legend />
        <Area type="monotone" dataKey="upper_ci" name="Upper 95% CI" stroke="none" fill="#CCFBF1" />
        <Area type="monotone" dataKey="lower_ci" name="Lower 95% CI" stroke="none" fill="#FFFFFF" />
        <Line type="monotone" dataKey="predicted_volume" name="Predicted Volume" stroke="#0F766E" strokeWidth={2.5} dot={false} />
      </ComposedChart>
    </ResponsiveContainer>
  </div>
);
